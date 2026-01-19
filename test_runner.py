#!/usr/bin/env python
"""
Automated test runner for FFT audio analyzer
Tests all audio files and displays results without GUI
"""

import sys
import os
import numpy as np
from scipy import signal
from scipy.io import wavfile

def load_audio(filename):
    """Load audio file (WAV format)"""
    try:
        sample_rate, audio_data = wavfile.read(filename)
        
        # Convert to mono if stereo
        if len(audio_data.shape) > 1:
            audio_data = np.mean(audio_data, axis=1)
        
        # Normalize to float32 in range [-1, 1]
        if audio_data.dtype == np.int16:
            audio_data = audio_data.astype(np.float32) / 32768.0
        elif audio_data.dtype == np.int32:
            audio_data = audio_data.astype(np.float32) / 2147483648.0
        
        return audio_data, sample_rate
    except Exception as e:
        print(f"Error loading {filename}: {e}")
        return None, None


def analyze_fft(audio_data, sampling_rate, center_freq, bandwidth):
    """Perform FFT analysis"""
    signal_data = audio_data.copy()
    fs = sampling_rate
    
    # Apply Hann window
    window = signal.windows.hann(len(signal_data), sym=False)
    signal_windowed = signal_data * window
    
    # Zero-padding for finer frequency resolution
    fft_size = 2 ** int(np.ceil(np.log2(len(signal_data) * 2)))
    fft_result = np.fft.fft(signal_windowed, fft_size)
    
    # Calculate magnitude spectrum
    magnitude = np.abs(fft_result) ** 2
    frequencies = np.fft.fftfreq(fft_size, 1.0 / fs)
    
    # Use only positive frequencies
    positive_freq_idx = frequencies >= 0
    frequencies = frequencies[positive_freq_idx]
    magnitude = magnitude[positive_freq_idx]
    
    # Find frequency band
    lower_freq = center_freq - bandwidth / 2
    upper_freq = center_freq + bandwidth / 2
    
    freq_band_idx = (frequencies >= lower_freq) & (frequencies <= upper_freq)
    
    # Calculate energy percentage
    band_energy = np.sum(magnitude[freq_band_idx])
    total_energy = np.sum(magnitude)
    
    if total_energy > 0:
        energy_pct = (band_energy / total_energy) * 100
    else:
        energy_pct = 0
    
    return energy_pct, frequencies, magnitude


def run_tests():
    """Run all tests"""
    test_dir = "/Users/idoshlomy/AUDIO_FFT /AUDIO_FFT/test_audio"
    
    # Test cases: (filename, center_freq, bandwidth, expected_behavior)
    test_cases = [
        ("test_440Hz.wav", 440, 50, "Peak at ~440 Hz (Concert A)"),
        ("test_1000Hz.wav", 1000, 100, "Peak at ~1000 Hz (reference)"),
        ("test_5000Hz.wav", 5000, 200, "Peak at ~5000 Hz (high freq)"),
        ("test_100Hz.wav", 100, 50, "Peak at ~100 Hz (bass)"),
        ("test_multi_440_1000_5000Hz.wav", 440, 100, "Multiple peaks visible"),
        ("test_multi_440_1000_5000Hz.wav", 1000, 100, "Multiple peaks visible"),
        ("test_chirp_100to5000Hz.wav", 2500, 500, "Continuous frequency range"),
    ]
    
    print("\n" + "="*80)
    print("FFT AUDIO ANALYZER - AUTOMATED TEST RESULTS")
    print("="*80 + "\n")
    
    for i, (filename, center_freq, bandwidth, expected) in enumerate(test_cases, 1):
        filepath = os.path.join(test_dir, filename)
        
        if not os.path.exists(filepath):
            print(f"[Test {i}] ✗ FAILED - File not found: {filename}")
            continue
        
        # Load and analyze
        audio_data, sample_rate = load_audio(filepath)
        if audio_data is None:
            print(f"[Test {i}] ✗ FAILED - Could not load: {filename}")
            continue
        
        energy_pct, frequencies, magnitude = analyze_fft(
            audio_data, sample_rate, center_freq, bandwidth
        )
        
        # Find peak frequency in the analyzed band
        lower_freq = center_freq - bandwidth / 2
        upper_freq = center_freq + bandwidth / 2
        band_idx = (frequencies >= lower_freq) & (frequencies <= upper_freq)
        
        if np.any(band_idx):
            peak_freq = frequencies[band_idx][np.argmax(magnitude[band_idx])]
            peak_magnitude = np.max(magnitude[band_idx])
        else:
            peak_freq = 0
            peak_magnitude = 0
        
        # Find overall peak
        overall_peak_freq = frequencies[np.argmax(magnitude)]
        
        # Format output
        print(f"[Test {i}] {'✓ PASS' if energy_pct > 5 else '○ INFO'}")
        print(f"  File: {filename}")
        print(f"  Fs (Sample Rate): {sample_rate} Hz")
        print(f"  Duration: {len(audio_data)/sample_rate:.2f} seconds")
        print(f"  Analysis Window: {center_freq - bandwidth/2:.1f} - {center_freq + bandwidth/2:.1f} Hz")
        print(f"  Energy in Band: {energy_pct:.2f}%")
        print(f"  Peak Freq (overall): {overall_peak_freq:.1f} Hz")
        print(f"  Peak Freq (in band): {peak_freq:.1f} Hz")
        print(f"  Expected: {expected}")
        print()
    
    print("="*80)
    print("Test Summary:")
    print("  ✓ = Energy successfully concentrated in analyzed frequency band")
    print("  ○ = Analysis complete, review frequency spectrum details")
    print("="*80 + "\n")


if __name__ == "__main__":
    run_tests()
