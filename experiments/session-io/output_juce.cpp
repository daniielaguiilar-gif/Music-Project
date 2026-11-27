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
    DeviceOutput(mp::io::Controlled& session, int block) : callback(session), block(block) {
        channels.setRange(0, 2, true);
    }

    void open(const char* api, const char* name) {
        const auto deviceName = juce::String::fromUTF8(name);
        for (auto* type : manager.getAvailableDeviceTypes()) {
            if (type->getTypeName() != juce::String::fromUTF8(api)) continue;
            type->scanForDevices();
            if (!type->getDeviceNames(false).contains(deviceName))
                throw std::runtime_error("Named output device is unavailable");
            device.reset(type->createDevice(deviceName, {}));
            break;
        }
        if (!device) throw std::runtime_error("Could not open the named audio API and device");
        if (device->getOutputChannelNames().size() < 2 ||
            !device->getAvailableSampleRates().contains(double(mp::io::OutputCallback::rate)) ||
            !device->getAvailableBufferSizes().contains(block))
            throw std::runtime_error("Output must advertise stereo, 48 kHz and the requested buffer size");
        const auto error = device->open({}, channels, mp::io::OutputCallback::rate, block);
        if (error.isNotEmpty()) throw std::runtime_error(error.toStdString());
        if (!matches(*device)) throw std::runtime_error("Device negotiated a different output configuration");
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

    bool active() { return callback.active() && device && device->isPlaying(); }

    void audioDeviceAboutToStart(juce::AudioIODevice* next) override {
        callback.start(next && matches(*next));
    }

    void audioDeviceIOCallbackWithContext(const float* const*, int, float* const* outputs,
                                          int count, int frames,
                                          const juce::AudioIODeviceCallbackContext&) override {
        callback.render(outputs, count, frames);
    }

    void audioDeviceStopped() override { callback.fault(); }
    void audioDeviceError(const juce::String&) override { callback.fault(); }

private:
    bool matches(juce::AudioIODevice& running) const {
        return running.getCurrentSampleRate() == mp::io::OutputCallback::rate &&
               running.getCurrentBufferSizeSamples() == block &&
               running.getActiveInputChannels().isZero() && running.getActiveOutputChannels() == channels;
    }

    juce::ScopedJuceInitialiser_GUI initialise;
    juce::AudioDeviceManager manager;
    mp::io::OutputCallback callback;
    int block;
    juce::BigInteger channels;
    std::unique_ptr<juce::AudioIODevice> device;
};
}

MP_EXPORT DeviceOutput* mp_open_output(mp::io::Controlled* session, const char* api, const char* name,
                                       int block, char* error, int errorSize) noexcept {
    const char* fallback = "Native output initialization failed";
    try {
        if (!session || !api || !*api || !name || !*name || block < 1 ||
            block > mp::io::OutputCallback::maxBlock)
            throw std::invalid_argument("Invalid output configuration");
        auto output = std::make_unique<DeviceOutput>(*session, block);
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

MP_EXPORT int mp_output_active(DeviceOutput* output) noexcept {
    try { return output && output->active(); }
    catch (...) { return 0; }
}

MP_EXPORT void mp_close_output(DeviceOutput* output) noexcept { delete output; }
