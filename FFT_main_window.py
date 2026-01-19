import sys
import os
import numpy as np
from scipy import signal
from scipy.io import wavfile
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QGridLayout, QPushButton, QLabel, QLineEdit, QDoubleSpinBox, 
                             QFileDialog, QGroupBox, QMessageBox)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QColor

try:
    import librosa
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False

try:
    from pydub import AudioSegment
    PYDUB_AVAILABLE = True
except ImportError:
    PYDUB_AVAILABLE = False


class AudioAnalysisWorker(QThread):
    """Worker thread for audio analysis to prevent GUI freezing"""
    analysis_complete = pyqtSignal(dict)
    
    def __init__(self, audio_data, sampling_rate, center_freq, bandwidth):
        super().__init__()
        self.audio_data = audio_data
        self.sampling_rate = sampling_rate
        self.center_freq = center_freq
        self.bandwidth = bandwidth
    
    def run(self):
        try:
            energy_pct, frequencies, magnitude = self.perform_fft_analysis()
            self.analysis_complete.emit({
                'success': True,
                'energy_percentage': energy_pct,
                'frequencies': frequencies,
                'magnitude': magnitude
            })
        except Exception as e:
            self.analysis_complete.emit({
                'success': False,
                'error': str(e)
            })
    
    def perform_fft_analysis(self):
        """Perform FFT analysis on audio signal"""
        signal_data = self.audio_data.copy()
        fs = self.sampling_rate
        
        # Apply Hann window to reduce spectral leakage
        window = signal.windows.hann(len(signal_data), sym=False)
        signal_windowed = signal_data * window
        
        # Zero-padding for finer frequency resolution
        fft_size = 2 ** int(np.ceil(np.log2(len(signal_data) * 2)))
        fft_result = np.fft.fft(signal_windowed, fft_size)
        
        # Calculate magnitude spectrum (in dB)
        magnitude = np.abs(fft_result[:fft_size // 2])
        magnitude_db = 20 * np.log10(magnitude + np.finfo(float).eps)
        
        # Frequency vector
        frequencies = np.arange(fft_size // 2) * fs / fft_size
        
        # Calculate power spectrum
        power_spectrum = np.abs(fft_result[:fft_size // 2]) ** 2
        
        # Find indices within bandwidth
        lower_freq = self.center_freq - self.bandwidth / 2
        upper_freq = self.center_freq + self.bandwidth / 2
        
        freq_idx = (frequencies >= lower_freq) & (frequencies <= upper_freq)
        
        # Calculate energy percentage (power in band / total power)
        band_power = np.sum(power_spectrum[freq_idx])
        total_power = np.sum(power_spectrum)
        
        energy_percentage = (band_power / total_power) * 100 if total_power > 0 else 0
        
        return energy_percentage, frequencies, magnitude_db


class FFTAudioAnalyzer(QMainWindow):
    """FFT Audio Frequency Energy Analyzer GUI Application"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle('FFT Audio Frequency Energy Analyzer')
        self.setGeometry(100, 100, 1200, 700)
        
        # Audio data storage
        self.audio_data = None
        self.sampling_rate = None
        self.file_path = None
        self.analysis_worker = None
        
        # Create main widget and layout
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QHBoxLayout(self.central_widget)
        self.main_layout.setContentsMargins(10, 10, 10, 10)
        self.main_layout.setSpacing(10)
        
        # Create left panel (controls)
        self.create_left_panel()
        
        # Create right panel (results)
        self.create_right_panel()
        
        # Add panels to main layout
        self.main_layout.addWidget(self.left_panel, 1)
        self.main_layout.addWidget(self.right_panel, 2)
        
        # Set window styling
        self.setStyleSheet("""
            QGroupBox {
                border: 1px solid gray;
                border-radius: 5px;
                margin-top: 10px;
                font-weight: bold;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 3px 0 3px;
            }
            QLabel {
                color: #333333;
            }
            QPushButton {
                background-color: #0078d4;
                color: white;
                border: none;
                border-radius: 3px;
                padding: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #106ebe;
            }
            QPushButton:pressed {
                background-color: #005a9e;
            }
        """)
    
    def create_left_panel(self):
        """Create left control panel"""
        self.left_panel = QGroupBox("Controls")
        left_layout = QVBoxLayout()
        
        # File selection section
        file_group = QGroupBox("Audio File")
        file_layout = QVBoxLayout()
        
        # Browse button
        self.browse_button = QPushButton("Select Audio File")
        self.browse_button.clicked.connect(self.browse_file)
        self.browse_button.setMinimumHeight(35)
        file_layout.addWidget(self.browse_button)
        
        # File path label
        file_label = QLabel("File:")
        file_label.setStyleSheet("font-weight: bold;")
        file_layout.addWidget(file_label)
        
        # File path display
        self.file_path_label = QLabel("No file selected")
        self.file_path_label.setStyleSheet("color: #808080;")
        self.file_path_label.setWordWrap(True)
        self.file_path_label.setMinimumHeight(40)
        file_layout.addWidget(self.file_path_label)
        
        file_group.setLayout(file_layout)
        left_layout.addWidget(file_group)
        
        # Control parameters section
        control_group = QGroupBox("Analysis Parameters")
        control_layout = QGridLayout()
        control_layout.setSpacing(10)
        
        # Center frequency
        center_freq_label = QLabel("Center Frequency (Hz):")
        center_freq_label.setStyleSheet("font-weight: bold; color: #FFFFFF;")
        center_freq_label.setMinimumWidth(150)
        self.center_frequency_input = QDoubleSpinBox()
        self.center_frequency_input.setValue(1000)
        self.center_frequency_input.setMinimum(0)
        self.center_frequency_input.setMaximum(1000000)
        self.center_frequency_input.setMinimumHeight(30)
        control_layout.addWidget(center_freq_label, 0, 0)
        control_layout.addWidget(self.center_frequency_input, 0, 1)
        
        # Bandwidth
        bandwidth_label = QLabel("Bandwidth (Hz):")
        bandwidth_label.setStyleSheet("font-weight: bold; color: #FFFFFF;")
        bandwidth_label.setMinimumWidth(150)
        self.bandwidth_input = QDoubleSpinBox()
        self.bandwidth_input.setValue(100)
        self.bandwidth_input.setMinimum(0)
        self.bandwidth_input.setMaximum(1000000)
        self.bandwidth_input.setMinimumHeight(30)
        control_layout.addWidget(bandwidth_label, 1, 0)
        control_layout.addWidget(self.bandwidth_input, 1, 1)
        
        control_group.setLayout(control_layout)
        left_layout.addWidget(control_group)
        
        # Analyze button
        self.analyze_button = QPushButton("Analyze")
        self.analyze_button.clicked.connect(self.analyze_audio)
        self.analyze_button.setMinimumHeight(40)
        analyze_font = QFont()
        analyze_font.setBold(True)
        analyze_font.setPointSize(14)
        self.analyze_button.setFont(analyze_font)
        left_layout.addWidget(self.analyze_button)
        
        # Status label
        self.status_label = QLabel("Ready")
        self.status_label.setStyleSheet("color: #008000; font-weight: bold;")
        self.status_label.setWordWrap(True)
        left_layout.addWidget(self.status_label)
        
        # Add stretch to fill remaining space
        left_layout.addStretch()
        
        self.left_panel.setLayout(left_layout)
    
    def create_right_panel(self):
        """Create right panel with FFT plot and results"""
        self.right_panel = QGroupBox("FFT Analysis Results")
        right_layout = QVBoxLayout()
        
        # Create matplotlib figure
        self.figure = Figure(figsize=(6, 5), dpi=100)
        self.canvas = FigureCanvas(self.figure)
        self.axes = self.figure.add_subplot(111)
        self.axes.set_xlabel('Frequency (Hz)')
        self.axes.set_ylabel('Magnitude (dB)')
        self.axes.set_title('FFT Magnitude Spectrum')
        self.axes.grid(True)
        right_layout.addWidget(self.canvas, 2)
        
        # Result panel for energy display
        result_group = QGroupBox("Energy Result")
        result_layout = QVBoxLayout()
        
        energy_label = QLabel("Power Energy in Band:")
        energy_label.setStyleSheet("font-weight: bold; color: #FFFFFF;")
        result_layout.addWidget(energy_label)
        
        self.energy_value = QLabel("0.00 %")
        energy_font = QFont()
        energy_font.setPointSize(32)
        energy_font.setBold(True)
        self.energy_value.setFont(energy_font)
        self.energy_value.setStyleSheet("color: #0078d4;")
        self.energy_value.setAlignment(Qt.AlignCenter)
        result_layout.addWidget(self.energy_value)
        
        result_group.setLayout(result_layout)
        right_layout.addWidget(result_group, 1)
        
        self.right_panel.setLayout(right_layout)
    
    def browse_file(self):
        """Open file browser dialog to select audio file"""
        file_dialog = QFileDialog()
        file_dialog.setFileMode(QFileDialog.ExistingFile)
        
        if LIBROSA_AVAILABLE:
            if PYDUB_AVAILABLE:
                file_filter = "Audio Files (*.wav *.mp3 *.flac *.m4a *.opus);;All Files (*.*)"
            else:
                file_filter = "Audio Files (*.wav *.mp3 *.flac *.m4a);;All Files (*.*)"
        else:
            file_filter = "WAV Files (*.wav);;All Files (*.*)"
        
        file_path, _ = file_dialog.getOpenFileName(
            self,
            "Select Audio File",
            "",
            file_filter
        )
        
        if file_path:
            self.file_path = file_path
            self.file_path_label.setText(file_path)
            
            try:
                self.load_audio_file(file_path)
                filename = os.path.basename(file_path)
                self.update_status(f"File loaded: {filename} (Fs = {int(self.sampling_rate)} Hz)", "green")
            except Exception as e:
                self.update_status(f"Error loading file: {str(e)}", "red")
                self.file_path_label.setText("No file selected")
    
    def load_audio_file(self, file_path):
        """Load audio file using librosa or scipy"""
        file_ext = os.path.splitext(file_path)[1].lower()
        
        try:
            # For .opus files, use librosa (most reliable)
            if file_ext == '.opus':
                if LIBROSA_AVAILABLE:
                    audio_data, self.sampling_rate = librosa.load(file_path, sr=None)
                else:
                    raise RuntimeError("librosa required for .opus format. Install: pip install librosa")
            
            elif file_ext == '.wav' and not LIBROSA_AVAILABLE:
                # Use scipy for WAV files
                self.sampling_rate, audio_data = wavfile.read(file_path)
                # Normalize to [-1, 1]
                if audio_data.dtype != np.float32 and audio_data.dtype != np.float64:
                    audio_data = audio_data.astype(np.float32) / np.iinfo(audio_data.dtype).max
            else:
                # Use librosa for other formats or if available
                if LIBROSA_AVAILABLE:
                    audio_data, self.sampling_rate = librosa.load(file_path, sr=None)
                else:
                    raise RuntimeError("librosa required for non-WAV formats. Install: pip install librosa")
            
            # Convert stereo to mono by averaging channels
            if audio_data.ndim > 1:
                self.audio_data = np.mean(audio_data, axis=1)
            else:
                self.audio_data = audio_data
        
        except Exception as e:
            self.audio_data = None
            self.sampling_rate = None
            raise e
    
    def analyze_audio(self):
        """Analyze audio button clicked"""
        if self.audio_data is None:
            self.update_status("Error: No audio file loaded", "red")
            return
        
        try:
            center_freq = self.center_frequency_input.value()
            bandwidth = self.bandwidth_input.value()
            
            # Validate inputs
            if center_freq <= 0 or bandwidth <= 0:
                self.update_status("Error: Frequency and bandwidth must be positive", "red")
                return
            
            if center_freq - bandwidth / 2 < 0:
                self.update_status("Error: Center frequency minus half bandwidth must be positive", "red")
                return
            
            # Disable button and start analysis in worker thread
            self.analyze_button.setEnabled(False)
            self.update_status("Analyzing...", "blue")
            
            self.analysis_worker = AudioAnalysisWorker(
                self.audio_data,
                self.sampling_rate,
                center_freq,
                bandwidth
            )
            self.analysis_worker.analysis_complete.connect(self.on_analysis_complete)
            self.analysis_worker.start()
        
        except Exception as e:
            self.update_status(f"Error: {str(e)}", "red")
            self.analyze_button.setEnabled(True)
    
    def on_analysis_complete(self, results):
        """Handle analysis completion"""
        self.analyze_button.setEnabled(True)
        
        if results['success']:
            energy_percentage = results['energy_percentage']
            frequencies = results['frequencies']
            magnitude = results['magnitude']
            
            # Plot spectrum
            self.plot_spectrum(frequencies, magnitude, 
                             self.center_frequency_input.value(),
                             self.bandwidth_input.value())
            
            # Update energy percentage display
            self.energy_value.setText(f"{energy_percentage:.2f} %")
            
            center_freq = self.center_frequency_input.value()
            bandwidth = self.bandwidth_input.value()
            lower_freq = center_freq - bandwidth / 2
            upper_freq = center_freq + bandwidth / 2
            
            self.update_status(
                f"Analysis complete - Energy: {energy_percentage:.2f}% at [{lower_freq:.0f}-{upper_freq:.0f} Hz]",
                "green"
            )
        else:
            self.update_status(f"Error: {results['error']}", "red")
    
    def plot_spectrum(self, frequencies, magnitude, center_freq, bandwidth):
        """Plot FFT spectrum with frequency band highlighted"""
        self.axes.clear()
        
        # Plot magnitude spectrum
        self.axes.plot(frequencies, magnitude, 'b', linewidth=1.5)
        
        # Highlight selected frequency band
        lower_freq = center_freq - bandwidth / 2
        upper_freq = center_freq + bandwidth / 2
        
        # Add shaded region for selected band
        y_min, y_max = self.axes.get_ylim()
        self.axes.fill_between([lower_freq, upper_freq], y_min, y_max, 
                               color='green', alpha=0.15)
        
        # Add vertical lines at band edges
        self.axes.axvline(lower_freq, color='green', linestyle='--', linewidth=1.5,
                         label=f'{lower_freq:.0f} Hz')
        self.axes.axvline(upper_freq, color='green', linestyle='--', linewidth=1.5,
                         label=f'{upper_freq:.0f} Hz')
        self.axes.axvline(center_freq, color='red', linestyle='-', linewidth=2,
                         label=f'Center: {center_freq:.0f} Hz')
        
        # Set labels and properties
        self.axes.set_xlabel('Frequency (Hz)')
        self.axes.set_ylabel('Magnitude (dB)')
        self.axes.set_title(f'FFT Magnitude Spectrum (Fs = {int(self.sampling_rate)} Hz)')
        self.axes.grid(True)
        self.axes.set_xlim([0, self.sampling_rate / 2])
        self.axes.legend(loc='upper right')
        
        # Refresh canvas
        self.figure.tight_layout()
        self.canvas.draw()
    
    def update_status(self, message, color="black"):
        """Update status label"""
        color_map = {
            "green": "#008000",
            "red": "#ff0000",
            "blue": "#0000ff",
            "black": "#000000"
        }
        self.status_label.setText(message)
        self.status_label.setStyleSheet(f"color: {color_map.get(color, color)}; font-weight: bold;")


def main():
    app = QApplication(sys.argv)
    analyzer = FFTAudioAnalyzer()
    analyzer.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
