import os
import threading
import subprocess
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import imageio_ffmpeg


class MergeApp:
    def __init__(self, root):
        self.root = root
        self.root.title("MP4 Audio and Video Merger")
        self.root.geometry("880x500")
        self.root.minsize(880, 500)

        self.video_path = tk.StringVar()
        self.audio_path = tk.StringVar()
        self.output_path = tk.StringVar()
        self.mode = tk.StringVar(value="compatibility")
        self.status = tk.StringVar(value="Ready")
        self.is_running = False

        self.build_ui()

    def build_ui(self):
        main = tk.Frame(self.root, padx=16, pady=16)
        main.pack(fill="both", expand=True)

        title = tk.Label(
            main,
            text="MP4 Audio and Video Merger",
            font=("Arial", 16, "bold")
        )
        title.grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 6))

        subtitle = tk.Label(
            main,
            text="Select one MP4 with video and one MP4 with audio, then merge them into a new MP4.",
            fg="gray"
        )
        subtitle.grid(row=1, column=0, columnspan=3, sticky="w", pady=(0, 14))

        main.grid_columnconfigure(1, weight=1)

        self._add_path_row(
            parent=main,
            row=2,
            label_text="Video MP4:",
            variable=self.video_path,
            button_text="Browse Video",
            command=self.choose_video
        )

        self._add_path_row(
            parent=main,
            row=3,
            label_text="Audio MP4:",
            variable=self.audio_path,
            button_text="Browse Audio",
            command=self.choose_audio
        )

        self._add_path_row(
            parent=main,
            row=4,
            label_text="Output MP4:",
            variable=self.output_path,
            button_text="Save Output",
            command=self.choose_output
        )

        tk.Label(main, text="Merge mode:").grid(row=5, column=0, sticky="w", pady=(10, 6))
        mode_box = ttk.Combobox(
            main,
            textvariable=self.mode,
            state="readonly",
            width=24,
            values=["compatibility", "fast_copy"]
        )
        mode_box.grid(row=5, column=1, sticky="w", pady=(10, 6))

        mode_tip = tk.Label(
            main,
            text="compatibility = safer, fast_copy = faster but may fail",
            fg="gray"
        )
        mode_tip.grid(row=6, column=1, columnspan=2, sticky="w", pady=(0, 12))

        button_bar = tk.Frame(main)
        button_bar.grid(row=7, column=0, columnspan=3, sticky="w", pady=(4, 10))

        self.merge_btn = tk.Button(
            button_bar,
            text="Start Merge",
            width=16,
            height=2,
            command=self.start_merge_thread
        )
        self.merge_btn.pack(side="left", padx=(0, 8))

        clear_btn = tk.Button(
            button_bar,
            text="Clear Paths",
            width=14,
            height=2,
            command=self.clear_paths
        )
        clear_btn.pack(side="left", padx=(0, 8))

        exit_btn = tk.Button(
            button_bar,
            text="Exit",
            width=10,
            height=2,
            command=self.root.destroy
        )
        exit_btn.pack(side="left")

        status_label = tk.Label(main, textvariable=self.status, fg="blue")
        status_label.grid(row=8, column=0, columnspan=3, sticky="w", pady=(0, 8))

        self.log_text = tk.Text(main, height=14, width=100)
        self.log_text.grid(row=9, column=0, columnspan=3, sticky="nsew")
        main.grid_rowconfigure(9, weight=1)

        self.log("Program started.")
        self.log("Use the buttons on the right to choose the input and output paths.")
        self.log("This tool uses the FFmpeg executable provided by imageio-ffmpeg.")

    def _add_path_row(self, parent, row, label_text, variable, button_text, command):
        tk.Label(parent, text=label_text).grid(row=row, column=0, sticky="w", pady=6)

        entry = tk.Entry(parent, textvariable=variable)
        entry.grid(row=row, column=1, sticky="ew", padx=(8, 8), pady=6)

        button = tk.Button(parent, text=button_text, width=14, command=command)
        button.grid(row=row, column=2, sticky="e", pady=6)

    def log(self, msg):
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        self.root.update_idletasks()

    def choose_video(self):
        path = filedialog.askopenfilename(
            title="Select video MP4",
            filetypes=[("MP4 files", "*.mp4"), ("All files", "*.*")]
        )
        if path:
            self.video_path.set(path)
            if not self.output_path.get().strip():
                base_dir = os.path.dirname(path)
                self.output_path.set(os.path.join(base_dir, "merged_output.mp4"))

    def choose_audio(self):
        path = filedialog.askopenfilename(
            title="Select audio MP4",
            filetypes=[("MP4 files", "*.mp4"), ("All files", "*.*")]
        )
        if path:
            self.audio_path.set(path)

    def choose_output(self):
        path = filedialog.asksaveasfilename(
            title="Select output MP4",
            defaultextension=".mp4",
            filetypes=[("MP4 files", "*.mp4")]
        )
        if path:
            self.output_path.set(path)

    def clear_paths(self):
        self.video_path.set("")
        self.audio_path.set("")
        self.output_path.set("")
        self.status.set("Ready")
        self.log("Paths cleared.")

    def validate_inputs(self):
        video = self.video_path.get().strip()
        audio = self.audio_path.get().strip()
        output = self.output_path.get().strip()

        if not video:
            messagebox.showerror("Error", "Please choose a video MP4 file.")
            return None
        if not audio:
            messagebox.showerror("Error", "Please choose an audio MP4 file.")
            return None
        if not output:
            messagebox.showerror("Error", "Please choose an output MP4 path.")
            return None
        if not os.path.exists(video):
            messagebox.showerror("Error", f"Video file does not exist:\n{video}")
            return None
        if not os.path.exists(audio):
            messagebox.showerror("Error", f"Audio file does not exist:\n{audio}")
            return None
        if os.path.abspath(video) == os.path.abspath(output):
            messagebox.showerror("Error", "The output file cannot be the same as the video input file.")
            return None
        if os.path.abspath(audio) == os.path.abspath(output):
            messagebox.showerror("Error", "The output file cannot be the same as the audio input file.")
            return None

        return video, audio, output

    def build_command(self, ffmpeg_exe, video, audio, output, mode):
        if mode == "fast_copy":
            return [
                ffmpeg_exe,
                "-y",
                "-i", video,
                "-i", audio,
                "-map", "0:v:0",
                "-map", "1:a:0",
                "-c", "copy",
                "-shortest",
                output,
            ]

        return [
            ffmpeg_exe,
            "-y",
            "-i", video,
            "-i", audio,
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac",
            "-shortest",
            output,
        ]

    def start_merge_thread(self):
        if self.is_running:
            messagebox.showinfo("Info", "A merge job is already running.")
            return

        validated = self.validate_inputs()
        if not validated:
            return

        thread = threading.Thread(target=self.merge_files, daemon=True)
        thread.start()

    def merge_files(self):
        self.is_running = True
        self.merge_btn.config(state="disabled")
        self.status.set("Merging...")

        try:
            validated = self.validate_inputs()
            if not validated:
                self.status.set("Ready")
                return

            video, audio, output = validated
            ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
            mode = self.mode.get().strip()

            self.log(f"FFmpeg path: {ffmpeg_exe}")
            self.log(f"Mode: {mode}")

            cmd = self.build_command(ffmpeg_exe, video, audio, output, mode)
            self.log("Running command:")
            self.log(" ".join(f'"{x}"' if " " in x else x for x in cmd))

            startupinfo = None
            if os.name == "nt":
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

            process = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                startupinfo=startupinfo,
            )

            self.log("")
            self.log("===== FFmpeg output start =====")
            self.log(process.stdout.strip() if process.stdout else "(no output)")
            self.log("===== FFmpeg output end =====")
            self.log("")

            if process.returncode == 0 and os.path.exists(output):
                self.status.set("Merge completed")
                self.log(f"Output file created: {output}")
                messagebox.showinfo("Success", f"Merge completed.\n\nOutput file:\n{output}")
            else:
                self.status.set("Merge failed")
                self.log(f"FFmpeg return code: {process.returncode}")
                messagebox.showerror(
                    "Failed",
                    "Merge failed. Try compatibility mode first, and make sure one file contains video and the other contains audio.",
                )

        except Exception as exc:
            self.status.set("Error")
            self.log(f"Exception: {repr(exc)}")
            messagebox.showerror("Error", f"Runtime error:\n{exc}")
        finally:
            self.is_running = False
            self.merge_btn.config(state="normal")


if __name__ == "__main__":
    root = tk.Tk()
    app = MergeApp(root)
    root.mainloop()
