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

using namespace winrt;
using namespace Windows::Devices::Enumeration;
using namespace Windows::Media::Capture;
using namespace Windows::Media::MediaProperties;
using namespace Windows::Storage;

void list(DeviceClass cls, const char* kind) {
    for (const auto& device : DeviceInformation::FindAllAsync(cls).get())
        std::cout << kind << '\t' << to_string(device.Id()) << '\t' << to_string(device.Name()) << '\n';
}

int wmain(int argc, wchar_t** argv) {
    try {
        init_apartment(apartment_type::multi_threaded);
        if (argc == 2 && std::wstring_view(argv[1]) == L"list") {
            list(DeviceClass::VideoCapture, "video");
            list(DeviceClass::AudioCapture, "audio");
            return 0;
        }
        if (argc == 3 && std::wstring_view(argv[1]) == L"duration") {
            auto file = StorageFile::GetFileFromPathAsync(argv[2]).get();
            const auto type = file.ContentType();
            const auto duration = std::wstring_view(type).substr(0, 6) == L"video/"
                ? file.Properties().GetVideoPropertiesAsync().get().Duration()
                : file.Properties().GetMusicPropertiesAsync().get().Duration();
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
        capture.InitializeAsync(settings).get();
        const std::filesystem::path path(argv[2]);
        auto folder = StorageFolder::GetFolderFromPathAsync(path.parent_path().native()).get();
        auto file = folder.CreateFileAsync(path.filename().native(), CreationCollisionOption::FailIfExists).get();
        auto profile = MediaEncodingProfile::CreateMp4(VideoEncodingQuality::Auto);
        if (!withAudio)
            profile.Audio(nullptr);
        capture.StartRecordToStorageFileAsync(profile, file).get();
        std::cout << "Recording" << std::endl;
        std::string message;
        std::getline(std::cin, message);
        capture.StopRecordAsync().get();
        return 0;
    } catch (const hresult_error& error) {
        std::cerr << to_string(error.message()) << '\n';
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
    }
    return 1;
}
