#!/usr/bin/env python
"""
Generate synthetic test audio files for FFT analyzer testing
Creates sine waves at different frequencies to test the FFT program
"""

import numpy as np
from scipy.io import wavfile
import os

def generate_sine_wave(frequency, duration, sample_rate=44100, amplitude=0.5):
    """
    Generate a sine wave at a specific frequency
    
    Args:
        frequency: Frequency in Hz
        duration: Duration in seconds
        sample_rate: Sample rate in Hz (default 44.1 kHz)
        amplitude: Amplitude (0-1)
    
    Returns:
        Audio data array
    """
    t = np.linspace(0, duration, int(sample_rate * duration))
    audio = amplitude * np.sin(2 * np.pi * frequency * t)
    return audio.astype(np.float32)


def generate_multi_frequency(frequencies, duration, sample_rate=44100, amplitude=0.5):
    """
    Generate audio with multiple frequencies (summed)
    
    Args:
        frequencies: List of frequencies in Hz
        duration: Duration in seconds
        sample_rate: Sample rate in Hz
        amplitude: Amplitude for each frequency
    
    Returns:
        Audio data array
    """
    t = np.linspace(0, duration, int(sample_rate * duration))
    audio = np.zeros_like(t)
    
    for freq in frequencies:
        audio += amplitude / len(frequencies) * np.sin(2 * np.pi * freq * t)
    
    return audio.astype(np.float32)


def save_audio(filename, audio_data, sample_rate=44100):
    """
    Save audio data as WAV file
    
    Args:
        filename: Output filename
        audio_data: Audio data array (float32, range -1 to 1)
        sample_rate: Sample rate in Hz
    """
    # Convert float32 (-1 to 1) to int16 (-32768 to 32767)
    audio_int16 = np.int16(audio_data * 32767)
    wavfile.write(filename, sample_rate, audio_int16)
    print(f"✓ Created: {filename}")


def main():
    """Generate all test audio files"""
    test_dir = "/Users/idoshlomy/AUDIO_FFT /AUDIO_FFT/test_audio"
    os.makedirs(test_dir, exist_ok=True)
    
    print("Generating test audio files...\n")
    
    # Test 1: 440 Hz sine wave (Concert A note)
    audio_440 = generate_sine_wave(frequency=440, duration=3)
    save_audio(os.path.join(test_dir, "test_440Hz.wav"), audio_440)
    print("   Purpose: Test detection of 440 Hz (Concert A)")
    print("   Recommended settings: Center Freq=440 Hz, Bandwidth=50 Hz\n")
    
    # Test 2: 1000 Hz sine wave
    audio_1000 = generate_sine_wave(frequency=1000, duration=3)
    save_audio(os.path.join(test_dir, "test_1000Hz.wav"), audio_1000)
    print("   Purpose: Test detection of 1000 Hz (reference tone)")
    print("   Recommended settings: Center Freq=1000 Hz, Bandwidth=100 Hz\n")
    
    # Test 3: 5000 Hz sine wave (high frequency)
    audio_5000 = generate_sine_wave(frequency=5000, duration=3)
    save_audio(os.path.join(test_dir, "test_5000Hz.wav"), audio_5000)
    print("   Purpose: Test detection of 5000 Hz (high frequency)")
    print("   Recommended settings: Center Freq=5000 Hz, Bandwidth=200 Hz\n")
    
    # Test 4: Multi-frequency (440 Hz + 1000 Hz + 5000 Hz)
    audio_multi = generate_multi_frequency([440, 1000, 5000], duration=3)
    save_audio(os.path.join(test_dir, "test_multi_440_1000_5000Hz.wav"), audio_multi)
    print("   Purpose: Test detection of multiple frequencies simultaneously")
    print("   Recommended settings: Try different frequency bands to isolate peaks\n")
    
    # Test 5: Low frequency bass (100 Hz)
    audio_100 = generate_sine_wave(frequency=100, duration=3)
    save_audio(os.path.join(test_dir, "test_100Hz.wav"), audio_100)
    print("   Purpose: Test detection of low frequency (bass)")
    print("   Recommended settings: Center Freq=100 Hz, Bandwidth=50 Hz\n")
    
    # Test 6: Chirp (frequency sweep)
    t = np.linspace(0, 3, int(44100 * 3))
    # Sweep from 100 Hz to 5000 Hz
    freq_sweep = 100 + (5000 - 100) * t / 3
    phase = 2 * np.pi * np.cumsum(freq_sweep) / 44100
    audio_chirp = 0.5 * np.sin(phase)
    save_audio(os.path.join(test_dir, "test_chirp_100to5000Hz.wav"), audio_chirp.astype(np.float32))
    print("   Purpose: Test frequency sweep from 100 Hz to 5000 Hz")
    print("   Recommended settings: Adjust center frequency to track the sweep\n")
    
    print("\n" + "="*70)
    print("Test files created successfully!")
    print("="*70)
    print("\nTo test the FFT analyzer:")
    print("1. Run: python FFT_main_window.py")
    print("2. Click 'Select Audio File'")
    print("3. Choose a test file from test_audio/ directory")
    print("4. Adjust Center Frequency and Bandwidth as recommended")
    print("5. Click 'Analyze' and observe the FFT plot")
    print("="*70)


if __name__ == "__main__":
    main()
