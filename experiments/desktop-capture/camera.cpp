#include <windows.h>
#include <objbase.h>
#include <winrt/Windows.Foundation.h>
#include <winrt/Windows.Foundation.Collections.h>
#include <winrt/Windows.ApplicationModel.h>
#include <winrt/Windows.Devices.Enumeration.h>
#include <winrt/Windows.Media.Capture.h>
#include <winrt/Windows.Media.MediaProperties.h>
#include <winrt/Windows.Storage.h>
#include <winrt/Windows.Storage.FileProperties.h>
#include <chrono>
#include <filesystem>
#include <iostream>
#include <stdexcept>
#include <string_view>
#include <thread>

using namespace winrt;
using namespace Windows::Devices::Enumeration;
using namespace Windows::Media::Capture;
using namespace Windows::Media::MediaProperties;
using namespace Windows::Storage;

void wait_for_event(HANDLE event) {
    DWORD index = 0;
    check_hresult(CoWaitForMultipleHandles(
        COWAIT_DISPATCH_CALLS | COWAIT_DISPATCH_WINDOW_MESSAGES, INFINITE, 1, &event, &index));
}

handle make_event() {
    handle event{CreateEventW(nullptr, TRUE, FALSE, nullptr)};
    if (!event)
        throw_last_error();
    return event;
}

template <typename Async>
auto wait_for(Async operation) {
    auto event = make_event();
    operation.Completed([signal = event.get()](const auto&, auto) { SetEvent(signal); });
    wait_for_event(event.get());
    return operation.GetResults();
}

void list(DeviceClass cls, const char* kind) {
    for (const auto& device : wait_for(DeviceInformation::FindAllAsync(cls)))
        std::cout << kind << '\t' << to_string(device.Id()) << '\t' << to_string(device.Name()) << '\n';
}

int wmain(int argc, wchar_t** argv) {
    try {
        init_apartment(apartment_type::single_threaded);
        if (argc == 2 && std::wstring_view(argv[1]) == L"list") {
            list(DeviceClass::VideoCapture, "video");
            list(DeviceClass::AudioCapture, "audio");
            return 0;
        }
        if (argc == 3 && std::wstring_view(argv[1]) == L"duration") {
            auto file = wait_for(StorageFile::GetFileFromPathAsync(argv[2]));
            const auto type = file.ContentType();
            const auto duration = std::wstring_view(type).substr(0, 6) == L"video/"
                ? wait_for(file.Properties().GetVideoPropertiesAsync()).Duration()
                : wait_for(file.Properties().GetMusicPropertiesAsync()).Duration();
            std::cout << std::chrono::duration_cast<std::chrono::milliseconds>(duration).count() << '\n';
            return 0;
        }
        if (argc != 5 || std::wstring_view(argv[1]) != L"record")
            throw std::runtime_error("Usage: list | duration FILE | record FILE VIDEO_ID AUDIO_ID");
        MediaCaptureInitializationSettings settings;
        settings.VideoDeviceId(argv[3]);
        const bool withAudio = std::wstring_view(argv[4]) != L"-";
        if (withAudio)
            settings.AudioDeviceId(argv[4]);
        settings.StreamingCaptureMode(withAudio ? StreamingCaptureMode::AudioAndVideo : StreamingCaptureMode::Video);
        MediaCapture capture;
        wait_for(capture.InitializeAsync(settings));
        const std::filesystem::path path(argv[2]);
        auto folder = wait_for(StorageFolder::GetFolderFromPathAsync(path.parent_path().native()));
        auto file = wait_for(folder.CreateFileAsync(path.filename().native(), CreationCollisionOption::FailIfExists));
        auto profile = MediaEncodingProfile::CreateMp4(VideoEncodingQuality::Auto);
        if (!withAudio)
            profile.Audio(nullptr);
        wait_for(capture.StartRecordToStorageFileAsync(profile, file));
        std::cout << "Recording" << std::endl;
        auto stop = make_event();
        std::thread reader([signal = stop.get()] {
            std::string message;
            std::getline(std::cin, message);
            SetEvent(signal);
        });
        wait_for_event(stop.get());
        reader.join();
        wait_for(capture.StopRecordAsync());
        return 0;
    } catch (const hresult_error& error) {
        std::cerr << to_string(error.message()) << '\n';
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
    }
    return 1;
}
