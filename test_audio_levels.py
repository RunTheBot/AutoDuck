"""
Test file to monitor real-time audio levels of applications
"""

import time
import logging
from pycaw.pycaw import AudioUtilities, IAudioMeterInformation
from comtypes import CoInitialize, CoUninitialize
import psutil

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)


def is_app_playing_audio_by_level(app_name, threshold=0.001):
    """
    Checks if a specific application is playing audio by monitoring its real-time volume level.
    
    :param app_name: The executable name of the application (e.g., 'Discord.exe').
    :param threshold: The minimum volume level to be considered 'playing sound'.
    :return: True if the app is playing audio above the threshold, False otherwise.
    """
    try:
        sessions = AudioUtilities.GetAllSessions()
        for session in sessions:
            if session.Process and session.Process.name().lower() == app_name.lower():
                try:
                    # Get the session's audio meter through the session control
                    session_control = session._ctl
                    if session_control:
                        meter = session_control.QueryInterface(IAudioMeterInformation)
                        if meter:
                            # Get the peak audio level for the session
                            peak_value = meter.GetPeakValue()
                            
                            # Debugging print statement to see what value is being returned
                            print(f"[{app_name}] Current peak audio level: {peak_value:.6f}")
                            
                            if peak_value > threshold:
                                return True
                except Exception as e:
                    logger.error(f"Error getting meter for {app_name}: {e}")
        return False
    except Exception as e:
        logger.error(f"Error checking audio level for {app_name}: {e}")
        return False


def monitor_all_app_levels():
    """Monitor audio levels for all applications."""
    CoInitialize()
    try:
        print("Monitoring all application audio levels...")
        print("Press Ctrl+C to stop\n")
        
        while True:
            try:
                sessions = AudioUtilities.GetAllSessions()
                active_apps = {}
                
                for session in sessions:
                    if session.Process:
                        try:
                            app_name = session.Process.name()
                            session_control = session._ctl
                            if session_control:
                                meter = session_control.QueryInterface(IAudioMeterInformation)
                                if meter:
                                    peak_value = meter.GetPeakValue()
                                    if peak_value > 0.001:  # Only show apps with some audio activity
                                        active_apps[app_name] = peak_value
                        except Exception as e:
                            continue
                
                if active_apps:
                    print(f"\nActive audio levels at {time.strftime('%H:%M:%S')}:")
                    for app, level in sorted(active_apps.items(), key=lambda x: x[1], reverse=True):
                        print(f"  {app}: {level:.6f}")
                else:
                    print(f"No audio activity detected at {time.strftime('%H:%M:%S')}")
                
                time.sleep(2)
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(2)
                
    except KeyboardInterrupt:
        print("\nStopping monitor...")
    finally:
        CoUninitialize()


def test_specific_apps():
    """Test specific priority applications for audio levels."""
    priority_apps = ['discord.exe', 'chrome.exe', 'spotify.exe', 'teams.exe', 'zoom.exe']
    
    CoInitialize()
    try:
        print("Testing specific priority apps...")
        print("Press Ctrl+C to stop\n")
        
        while True:
            print(f"\nAudio check at {time.strftime('%H:%M:%S')}:")
            any_playing = False
            
            for app in priority_apps:
                is_playing = is_app_playing_audio_by_level(app, threshold=0.001)
                status = "🔊 PLAYING" if is_playing else "🔇 Silent"
                print(f"  {app}: {status}")
                if is_playing:
                    any_playing = True
            
            print(f"\nShould duck other apps: {'YES' if any_playing else 'NO'}")
            print("-" * 40)
            
            time.sleep(3)
            
    except KeyboardInterrupt:
        print("\nStopping test...")
    finally:
        CoUninitialize()


def main():
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "all":
        monitor_all_app_levels()
    elif len(sys.argv) > 1 and sys.argv[1] == "test":
        test_specific_apps()
    else:
        print("Audio Level Test Utility")
        print("Usage:")
        print("  python test_audio_levels.py all   - Monitor all app audio levels")
        print("  python test_audio_levels.py test  - Test specific priority apps")
        print("\nExample:")
        print("  python test_audio_levels.py all")


if __name__ == "__main__":
    main()