"""Convert a local audio file into the PCM WAV used by Studio."""

import sys
import wave

import av


def decode(source, target):
    with open(source, "rb") as input_file, av.open(input_file) as container, wave.open(target, "wb") as wav:
        if not container.streams.audio:
            raise ValueError("The file has no audio stream.")
        wav.setparams((2, 2, 48000, 0, "NONE", "not compressed"))
        resampler = av.AudioResampler(format="s16", layout="stereo", rate=48000)
        frames = 0

        def append(output):
            nonlocal frames
            frames += output.samples
            if frames > 120 * 48000:
                raise ValueError("SND0 source audio exceeds 120 seconds.")
            wav.writeframesraw(bytes(output.planes[0])[:output.samples * 4])

        for frame in container.decode(audio=0):
            frame.pts = None
            for output in resampler.resample(frame):
                append(output)
        for output in resampler.resample(None):
            append(output)
        if not frames:
            raise ValueError("The decoder produced no audio samples.")


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3:
            raise ValueError("Usage: studio-audio-decode INPUT OUTPUT.wav")
        decode(sys.argv[1], sys.argv[2])
    except (OSError, ValueError, av.FFmpegError) as error:
        print(error, file=sys.stderr)
        raise SystemExit(1) from error
