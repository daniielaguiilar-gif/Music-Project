// Optional native output for the session bridge. All device management runs on the UI thread.
#include "output_callback.hpp"
#include <juce_audio_devices/juce_audio_devices.h>
#include <juce_events/juce_events.h>
#include <cstdio>
#include <memory>
#include <stdexcept>

#if defined(_WIN32)
#define MP_EXPORT extern "C" __declspec(dllexport)
#else
#define MP_EXPORT extern "C" __attribute__((visibility("default")))
#endif

namespace {
class DeviceOutput final : public juce::AudioIODeviceCallback {
public:
    DeviceOutput(mp::io::Controlled& session, int block, bool capture)
        : callback(session, capture), rate(session.sampleRate()), block(block) {
        if (capture) inputs.setBit(0);
        channels.setRange(0, 2, true);
    }

    void open(const char* api, const char* name) {
        const auto deviceName = juce::String::fromUTF8(name);
        for (auto* type : manager.getAvailableDeviceTypes()) {
            if (type->getTypeName() != juce::String::fromUTF8(api)) continue;
            type->scanForDevices();
            if (!type->getDeviceNames(false).contains(deviceName))
                throw std::runtime_error("Named output device is unavailable");
            if (!inputs.isZero() && !type->getDeviceNames(true).contains(deviceName))
                throw std::runtime_error("The selected output must also expose its named input");
            device.reset(type->createDevice(deviceName, inputs.isZero() ? juce::String{} : deviceName));
            break;
        }
        if (!device) throw std::runtime_error("Could not open the named audio API and device");
        const auto advertised = device->getAvailableBufferSizes();
        const auto preferred = device->getDefaultBufferSize();
        const auto validBlock = [](int frames) {
            return frames > 0 && frames <= mp::io::OutputCallback::maxBlock;
        };
        if (!advertised.isEmpty() && !advertised.contains(block)) {
            if (validBlock(preferred)) {
                block = preferred;
            } else {
                for (const auto frames : advertised) {
                    if (validBlock(frames)) {
                        block = frames;
                        break;
                    }
                }
            }
        }
        const auto error = device->open(inputs, channels, rate, block);
        if (error.isNotEmpty()) {
            throw std::runtime_error("Could not open " + deviceName.toStdString() + ": " +
                                     error.toStdString());
        }
        if (device->getCurrentSampleRate() != rate)
            throw std::runtime_error("The driver opened at " + std::to_string(device->getCurrentSampleRate()) +
                                     " Hz. Choose " + std::to_string(static_cast<int>(device->getCurrentSampleRate())) + " Hz in Audio Settings if supported.");
        if (!validBlock(device->getCurrentBufferSizeSamples()))
            throw std::runtime_error("The driver opened with an unsupported buffer of " +
                                     std::to_string(device->getCurrentBufferSizeSamples()) + " frames.");
        if (device->getActiveInputChannels() != inputs)
            throw std::runtime_error("The driver did not open the requested input channel configuration.");
        if (device->getActiveOutputChannels() != channels)
            throw std::runtime_error("The driver did not open output channels 1 and 2.");
        actualBlock = device->getCurrentBufferSizeSamples();
        device->start(this);
        if (!active()) throw std::runtime_error("Output callback did not start with the requested configuration");
    }

    ~DeviceOutput() override {
        if (device) {
            device->stop();
            device->close();
            callback.disconnectAfterQuiescence();
        }
    }

    void readInfo(int* values) const noexcept {
        values[0] = rate;
        values[1] = actualBlock;
        values[2] = callback.framesReceived();
    }

    bool active() { return callback.active() && device && device->isPlaying(); }

    void audioDeviceAboutToStart(juce::AudioIODevice* next) override {
        callback.start(next && matches(*next));
    }

    void audioDeviceIOCallbackWithContext(const float* const* in, int inputCount, float* const* outputs,
                                          int count, int frames,
                                          const juce::AudioIODeviceCallbackContext&) override {
        callback.render(outputs, count, frames, in, inputCount);
    }

    void audioDeviceStopped() override { callback.fault(); }
    void audioDeviceError(const juce::String&) override { callback.fault(); }

private:
    bool matches(juce::AudioIODevice& running) const {
        return running.getCurrentSampleRate() == rate &&
               running.getCurrentBufferSizeSamples() > 0 &&
               running.getCurrentBufferSizeSamples() <= mp::io::OutputCallback::maxBlock &&
               running.getActiveInputChannels() == inputs && running.getActiveOutputChannels() == channels;
    }

    juce::ScopedJuceInitialiser_GUI initialise;
    juce::AudioDeviceManager manager;
    mp::io::OutputCallback callback;
    const int rate;
    int block, actualBlock = 0;
    juce::BigInteger channels, inputs;
    std::unique_ptr<juce::AudioIODevice> device;
};
}

static DeviceOutput* openDevice(mp::io::Controlled* session, const char* api, const char* name,
                                       int block, bool capture, char* error, int errorSize) noexcept {
    const char* fallback = "Native output initialization failed";
    try {
        if (!session || !api || !*api || !name || !*name || block < 1 ||
            block > mp::io::OutputCallback::maxBlock)
            throw std::invalid_argument("Invalid output configuration");
        auto output = std::make_unique<DeviceOutput>(*session, block, capture);
        output->open(api, name);
        return output.release();
    } catch (const std::exception& e) {
        if (error && errorSize > 0) std::snprintf(error, errorSize, "%s", e.what());
        return nullptr;
    } catch (...) {
        if (error && errorSize > 0) std::snprintf(error, errorSize, "%s", fallback);
        return nullptr;
    }
}

MP_EXPORT DeviceOutput* mp_open_output(mp::io::Controlled* session, const char* api, const char* name,
                                       int block, char* error, int errorSize) noexcept {
    return openDevice(session, api, name, block, false, error, errorSize);
}

MP_EXPORT DeviceOutput* mp_open_duplex(mp::io::Controlled* session, const char* api, const char* name,
                                       int block, char* error, int errorSize) noexcept {
    return openDevice(session, api, name, block, true, error, errorSize);
}

MP_EXPORT int mp_output_active(DeviceOutput* output) noexcept {
    try { return output && output->active(); }
    catch (...) { return 0; }
}

MP_EXPORT int mp_output_info(DeviceOutput* output, int* values) noexcept {
    if (!output || !values) return 0;
    output->readInfo(values);
    return 1;
}

MP_EXPORT int mp_dispatch_output_events() noexcept {
    try { return juce::MessageManager::getInstance()->runDispatchLoopUntil(20); }
    catch (...) { return 0; }
}

MP_EXPORT void mp_close_output(DeviceOutput* output) noexcept { delete output; }
