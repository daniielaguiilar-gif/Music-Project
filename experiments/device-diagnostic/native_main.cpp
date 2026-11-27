// Experimental JUCE adapter. No device is opened by list/inspect.
#include <juce_audio_devices/juce_audio_devices.h>
#include <juce_events/juce_events.h>
#include "probe_core.hpp"
#include <chrono>
#include <iostream>
#include <memory>
#include <string>

namespace {
void usage() {
    std::cout << "list\ninspect API INPUT_NAME OUTPUT_NAME\n"
              << "run API INPUT_NAME OUTPUT_NAME RATE BUFFER INPUT_INDEX OUTPUT_INDEX SECONDS --confirm\n"
              << "Use '-' for an unused device and -1 for its channel. Indices start at zero.\n"
              << "Run opens only named devices, captures in memory, and optionally emits a -30 dBFS tone.\n"
              << "Turn down monitor volume first, disable input monitoring, avoid loopbacks/feedback.\n";
}
int integer(const char* s) {
    std::size_t used = 0;
    int n = std::stoi(s, &used);
    if (used != std::string(s).size()) throw std::invalid_argument("invalid integer");
    return n;
}
void channels(const char* label, const juce::StringArray& names) {
    std::cout << label << "\n";
    for (int i = 0; i < names.size(); ++i)
        std::cout << "  " << i << ": " << names[i] << "\n";
}
class Callback final : public juce::AudioIODeviceCallback {
public:
    Callback(ProbeCore& p, int r, int b, juce::BigInteger in, juce::BigInteger out)
        : core(p), rate(r), block(b), inputMask(std::move(in)), outputMask(std::move(out)) {}
    void audioDeviceAboutToStart(juce::AudioIODevice* d) override {
        if (started.exchange(true) || !d || d->getCurrentSampleRate() != rate ||
            d->getCurrentBufferSizeSamples() != block ||
            d->getActiveInputChannels() != inputMask || d->getActiveOutputChannels() != outputMask)
            core.fail();
    }
    void audioDeviceIOCallbackWithContext(const float* const* in, int ni, float* const* out,
                                          int no, int n, const juce::AudioIODeviceCallbackContext&) override {
        core.process(in, ni, out, no, n);
    }
    void audioDeviceStopped() override {
        if (core.frames.load() != core.length) core.fail();
    }
    void audioDeviceError(const juce::String&) override { core.fail(); }
private:
    ProbeCore& core;
    int rate, block;
    juce::BigInteger inputMask, outputMask;
    std::atomic<bool> started{false};
};
}

int main(int argc, char** argv) {
    try {
        const std::string mode = argc > 1 ? argv[1] : "help";
        if (mode == "help") { usage(); return 0; }
        if (!((mode == "list" && argc == 2) || (mode == "inspect" && argc == 5) ||
              (mode == "run" && argc == 11 && std::string(argv[10]) == "--confirm"))) {
            usage(); return 2;
        }
        juce::ScopedJuceInitialiser_GUI init;
        juce::AudioDeviceManager manager;
        const auto& types = manager.getAvailableDeviceTypes();
        juce::AudioIODeviceType* selected = nullptr;
        for (auto* t : types) {
            t->scanForDevices();
            if (mode == "list") {
                std::cout << "API: " << t->getTypeName() << "\n";
                channels("Input devices", t->getDeviceNames(true));
                channels("Output devices", t->getDeviceNames(false));
            } else if (t->getTypeName() == juce::String(argv[2])) selected = t;
        }
        if (mode == "list") {
            std::cout << "Enumeration only; no stream opened.\n"; return 0;
        }
        if (!selected) throw std::runtime_error("exact audio API not found");
        const juce::String input = std::string(argv[3]) == "-" ? juce::String{} : juce::String(argv[3]);
        const juce::String output = std::string(argv[4]) == "-" ? juce::String{} : juce::String(argv[4]);
        if ((input.isEmpty() && output.isEmpty()) ||
            (input.isNotEmpty() && !selected->getDeviceNames(true).contains(input)) ||
            (output.isNotEmpty() && !selected->getDeviceNames(false).contains(output)))
            throw std::runtime_error("exact device name not found");
        // Initial proof deliberately avoids separate hardware clocks.
        if (input.isNotEmpty() && output.isNotEmpty() && input != output)
            throw std::runtime_error("initial duplex probe requires the same named input/output device");
        std::unique_ptr<juce::AudioIODevice> device(selected->createDevice(output, input));
        if (!device) throw std::runtime_error("could not construct selected device");
        const auto ins = device->getInputChannelNames(), outs = device->getOutputChannelNames();
        channels("Input channels", ins); channels("Output channels", outs);
        if (mode == "inspect")
            std::cout << "Detected rate: " << device->getCurrentSampleRate()
                      << "\nPreferred buffer: " << device->getDefaultBufferSize() << "\n";
        std::cout << "Advertised rates:";
        for (auto r : device->getAvailableSampleRates()) std::cout << " " << r;
        std::cout << "\nAdvertised buffer sizes:";
        for (auto b : device->getAvailableBufferSizes()) std::cout << " " << b;
        std::cout << "\n";
        if (mode == "inspect") return 0;
        int rate = integer(argv[5]), block = integer(argv[6]), in = integer(argv[7]);
        int out = integer(argv[8]), seconds = integer(argv[9]);
        if ((input.isEmpty() != (in == -1)) || (output.isEmpty() != (out == -1)) ||
            in >= ins.size() || out >= outs.size() ||
            !device->getAvailableSampleRates().contains(double(rate)) ||
            !device->getAvailableBufferSizes().contains(block))
            throw std::runtime_error("selection is not advertised by the named device");
        ProbeCore core(rate, seconds, in, out);
        juce::BigInteger im, om;
        if (in >= 0) im.setBit(in);
        if (out >= 0) om.setBit(out);
        auto error = device->open(im, om, rate, block);
        if (error.isNotEmpty()) throw std::runtime_error(error.toStdString());
        if (device->getCurrentSampleRate() != rate || device->getCurrentBufferSizeSamples() != block ||
            device->getActiveInputChannels() != im || device->getActiveOutputChannels() != om) {
            device->close();
            throw std::runtime_error("negotiated configuration differs; refusing to start");
        }
        std::cout << "Actual rate: " << rate << ", buffer: " << block
                  << "\nReported input/output latency in samples: " << device->getInputLatencyInSamples()
                  << "/" << device->getOutputLatencyInSamples() << "\n";
        Callback callback(core, rate, block, im, om);
        device->start(&callback);
        const auto deadline = std::chrono::steady_clock::now() + std::chrono::seconds(seconds + 5);
        while (!core.failed.load() && core.frames.load() < core.length &&
               std::chrono::steady_clock::now() < deadline) {
            if (!juce::MessageManager::getInstance()->runDispatchLoopUntil(10)) break;
        }
        const int xruns = device->getXRunCount();
        device->stop();
        device->close();
        const auto frames = core.frames.load();
        if (in >= 0) {
            double sum = 0, peak = 0;
            for (std::size_t i = 0; i < frames; ++i) {
                const double x = core.inputAfterStop()[i];
                sum += x*x; peak = std::max(peak, std::abs(x));
            }
            std::cout << "Capture peak: " << peak << ", RMS: " << (frames ? std::sqrt(sum/frames) : 0) << "\n";
        }
        std::cout << "Frames: " << frames << "/" << core.length << "\nDriver xrun count: ";
        if (xruns < 0) std::cout << "unavailable";
        else std::cout << xruns;
        std::cout << "\nNo measured loopback latency; capture discarded on exit.\n";
        const bool complete = !core.failed.load() && frames == core.length;
        std::cout << (complete ? "Probe completed (not a stability certification)" : "Probe interrupted or faulted") << "\n";
        return complete && xruns <= 0 ? 0 : 1;
    } catch (const std::exception& e) {
        std::cerr << e.what() << "\n";
        return 1;
    }
}
