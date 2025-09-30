"""
AutoDuck - Minimal Windows Audio Ducking System
Automatically reduces volume of non-priority apps when priority apps are playing audio.
"""

import time
import threading
import logging
from typing import List, Dict, Optional
from dataclasses import dataclass

from pycaw.pycaw import AudioUtilities, AudioSession, IAudioMeterInformation
import psutil
import comtypes


@dataclass
class VolumeState:
    original_volume: float
    is_ducked: bool = False


class AudioDucker:
    def __init__(self, priority_apps: List[str], duck_volume: float = 0.2, fade_duration: float = 1):
        self.priority_apps = {app.lower() for app in priority_apps}
        self.duck_volume = max(0.0, min(1.0, duck_volume))
        self.fade_duration = fade_duration
        self.volume_states: Dict[int, VolumeState] = {}
        self.running = False
        self.monitor_thread = None
        
        logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
        self.logger = logging.getLogger(__name__)

    def get_audio_sessions(self) -> List[AudioSession]:
        try:
            return [s for s in AudioUtilities.GetAllSessions() if s.Process is not None]
        except Exception as e:
            self.logger.error(f"Error getting sessions: {e}")
            return []

    def get_process_name(self, session: AudioSession) -> Optional[str]:
        try:
            if session.Process and session.Process.pid:
                return psutil.Process(session.Process.pid).name().lower()
        except (psutil.NoSuchProcess, AttributeError):
            pass
        return None

    def is_app_playing_audio_by_level(self, session: AudioSession, threshold: float = 0.001) -> bool:
        """Check if a session is actually playing audio by measuring peak levels."""
        try:
            # Get the session's audio meter through the session control
            session_control = session._ctl
            if session_control:
                meter = session_control.QueryInterface(IAudioMeterInformation)
                if meter:
                    peak_value = meter.GetPeakValue()
                    return peak_value > threshold
        except Exception as e:
            self.logger.debug(f"Error getting audio meter: {e}")
        return False

    def is_priority_active(self) -> bool:
        for session in self.get_audio_sessions():
            process_name = self.get_process_name(session)
            if process_name in self.priority_apps:
                try:
                    # Check if session is not muted and has volume
                    volume = session.SimpleAudioVolume
                    if volume.GetMute() or volume.GetMasterVolume() == 0:
                        continue
                    
                    # Check if actually playing audio
                    if self.is_app_playing_audio_by_level(session):
                        self.logger.debug(f"Priority app {process_name} is actively playing audio")
                        return True
                except Exception as e:
                    self.logger.debug(f"Error checking {process_name}: {e}")
                    continue
        return False

    def fade_volume(self, session: AudioSession, target_volume: float, fade_time: float = None):
        """Gradually fade session volume to target level."""
        if fade_time is None:
            fade_time = self.fade_duration
            
        try:
            volume_interface = session.SimpleAudioVolume
            current_volume = volume_interface.GetMasterVolume()
            
            # If volumes are very close, just set directly
            if abs(current_volume - target_volume) < 0.02:
                volume_interface.SetMasterVolume(target_volume, None)
                return
            
            # Calculate fade parameters
            steps = max(10, int(fade_time * 20))  # 20 steps per second minimum
            volume_diff = target_volume - current_volume
            step_size = volume_diff / steps
            step_delay = fade_time / steps
            
            # Perform gradual fade
            for i in range(steps):
                new_volume = current_volume + (step_size * (i + 1))
                new_volume = max(0.0, min(1.0, new_volume))  # Clamp to valid range
                volume_interface.SetMasterVolume(new_volume, None)
                time.sleep(step_delay)
                
                # Check if we should stop (app might have closed)
                if not self.running:
                    break
                    
        except Exception as e:
            self.logger.error(f"Error fading volume: {e}")

    def get_stable_session_id(self, session: AudioSession) -> str:
        """Get a stable identifier for a session based on process info."""
        try:
            if session.Process and session.Process.pid:
                # Use PID + process name for more stable tracking
                return f"{session.Process.pid}_{session.Process.name().lower()}"
        except Exception:
            pass
        return str(id(session))  # Fallback to object ID

    def duck_sessions(self, should_duck: bool):
        for session in self.get_audio_sessions():
            try:
                process_name = self.get_process_name(session)
                if not process_name or process_name in self.priority_apps:
                    continue
                
                session_id = self.get_stable_session_id(session)
                volume_interface = session.SimpleAudioVolume
                current_volume = volume_interface.GetMasterVolume()
                
                if should_duck:
                    if session_id not in self.volume_states:
                        self.volume_states[session_id] = VolumeState(current_volume)
                        self.logger.info(f"Ducking {process_name} (ID: {session_id}): {current_volume:.2f} -> {self.duck_volume:.2f}")
                        # Use threading for smooth fade without blocking
                        fade_thread = threading.Thread(
                            target=self.fade_volume, 
                            args=(session, self.duck_volume),
                            daemon=True
                        )
                        fade_thread.start()
                        self.volume_states[session_id].is_ducked = True
                    # else: already ducked, skip
                else:
                    if session_id in self.volume_states and self.volume_states[session_id].is_ducked:
                        original = self.volume_states[session_id].original_volume
                        self.logger.info(f"Restoring {process_name} (ID: {session_id}): {current_volume:.2f} -> {original:.2f}")
                        # Use threading for smooth fade without blocking
                        fade_thread = threading.Thread(
                            target=self.fade_volume, 
                            args=(session, original),
                            daemon=True
                        )
                        fade_thread.start()
                        del self.volume_states[session_id]
                    elif session_id in self.volume_states:
                        self.logger.debug(f"Found {process_name} but not marked as ducked")
                    else:
                        self.logger.debug(f"No volume state found for {process_name} (ID: {session_id})")
                        
            except Exception as e:
                self.logger.error(f"Error processing session: {e}")

    def monitor_loop(self):
        # Initialize COM in this thread
        try:
            comtypes.CoInitialize()
            self.logger.info("Audio ducking started")
            last_state = False
            
            while self.running:
                try:
                    priority_active = self.is_priority_active()
                    if priority_active != last_state:
                        self.logger.info(f"Priority apps active: {priority_active}")
                        self.duck_sessions(priority_active)
                        last_state = priority_active
                    time.sleep(0.5)
                except Exception as e:
                    self.logger.error(f"Monitor error: {e}")
                    time.sleep(1)
        finally:
            # Clean up COM
            try:
                comtypes.CoUninitialize()
            except:
                pass

    def start(self):
        self.running = True
        self.monitor_thread = threading.Thread(target=self.monitor_loop, daemon=True)
        self.monitor_thread.start()

    def stop(self):
        self.running = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=3)
        # Restore all volumes
        self.duck_sessions(False)
        self.logger.info("Audio ducking stopped")


def main():
    # Configure your priority apps here
    priority_apps = [
        'discord.exe',
        'teams.exe', 
        'zoom.exe',
        'obs64.exe',
        'chrome.exe',
    ]
    
    ducker = AudioDucker(priority_apps, duck_volume=0.15, fade_duration=0.1)
    
    try:
        print("AutoDuck - Audio Ducking System")
        print(f"Priority apps: {', '.join(priority_apps)}")
        print("Press Ctrl+C to stop...\n")
        
        ducker.start()
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        ducker.stop()


if __name__ == "__main__":
    main()