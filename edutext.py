import whisper
import os
from tqdm import tqdm
import argparse


def transcribe_audio(audio_path, output_path, model, verbose=False):
    print(f"\n[+] Transcribing: {audio_path}")
    
    # Options for better accuracy
    options = dict(
        beam_size=5,
        best_of=5,
        temperature=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
        language="id",
        task="transcribe"
    )

    result = model.transcribe(audio_path, **options)
    segments = result["segments"]

    if verbose:
        # Word-level timestamps (requires newer version of whisper or patched model)
        try:
            from whisper.utils import get_writer
            writer = get_writer("all", output_folder=None)
            words_text = writer.get_prompt(result, audio_path)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(words_text)
        except Exception as e:
            print(f"[!] Word-level not available, using segment fallback: {e}")
            readable_text = "\n\n".join([seg["text"].strip() for seg in segments])
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(readable_text)
    else:
        readable_text = "\n\n".join([seg["text"].strip() for seg in segments])
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(readable_text)

    print(f"[✓] Saved: {output_path}")


def transcribe_all_in_folder(folder_path, output_folder, model_size="base", verbose=False):
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)

    print(f"[+] Loading model: {model_size} (optimize for 8GB RAM)")
    model = whisper.load_model(model_size)

    files = [f for f in os.listdir(folder_path) if f.lower().endswith(('.mp3', '.wav', '.m4a', '.webm'))]
    error_log_path = os.path.join(output_folder, "errors.log")

    for filename in tqdm(files, desc="Transcribing Files"):
        audio_path = os.path.join(folder_path, filename)
        output_filename = os.path.splitext(filename)[0] + ".txt"
        output_path = os.path.join(output_folder, output_filename)

        try:
            transcribe_audio(audio_path, output_path, model, verbose=verbose)
        except Exception as e:
            tqdm.write(f"[!] Error transcribing {filename}: {e}")
            with open(error_log_path, "a", encoding="utf-8") as log_f:
                log_f.write(f"[!] Error transcribing {filename}: {str(e)}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Whisper Batch Transcription Tool")
    parser.add_argument("--input_folder", type=str, default="data", help="Folder containing audio files")
    parser.add_argument("--output_folder", type=str, default="transkrip", help="Folder to save transcriptions")
    parser.add_argument("--model_size", type=str, default="small", choices=["tiny", "base", "small"],
                        help="Model size: tiny/base/small (recommended for 8GB RAM)")
    parser.add_argument("--verbose", action="store_true", help="Enable word-level timestamps if available")

    args = parser.parse_args()

    transcribe_all_in_folder(args.input_folder, args.output_folder, args.model_size, args.verbose)