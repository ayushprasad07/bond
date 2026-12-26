"""Converts a video frame into a grid of character indices."""
import cv2
import numpy as np

CHARSETS = {
    "Classic": " .:-=+*#%@",
    "Extended": " .'`^\",:;Il!i><~+_-?][}{1)(|/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$",
    "Symbols": " .·:~-+=*×÷¤§¶#%&@",
    "Blocks": " ░▒▓█",
}

class AsciiEngine:
    def __init__(self, levels, cols, rows, brightness=0, contrast=1.0, gamma=1.0, stability=6):
        self.levels, self.size, self.stability = levels, (cols, rows), stability
        x = np.arange(256, dtype=np.float32)
        x = np.clip((x - 128) * contrast + 128 + brightness, 0, 255) / 255
        # One fixed lookup table for the whole video prevents brightness pumping.
        self.lut = np.uint8(np.round(x ** gamma * 255))
        self.previous = None
        self.word_length = 0

    def convert(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        small = cv2.resize(gray, self.size, interpolation=cv2.INTER_AREA)
        values = cv2.LUT(small, self.lut).astype(np.int16)
        if self.previous is not None:  # ignore tiny noise to reduce flicker
            values = np.where(np.abs(values - self.previous) <= self.stability, self.previous, values)
        self.previous = values
        if self.word_length:
            return self._word_grid(values)
        return (values.astype(np.int32) * (self.levels - 1) + 127) // 255

    def _word_grid(self, values):
        """Repeat the word across the grid; brighter areas get heavier letters."""
        cols, rows = self.size
        level = (values.astype(np.int32) * 4 + 127) // 255  # 0 = blank, 4 = boldest
        pos = (np.arange(rows * cols) % self.word_length).reshape(rows, cols)
        return np.where(level > 0, 1 + (level - 1) * self.word_length + pos, 0)
