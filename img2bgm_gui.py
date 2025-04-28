# img2bgm_gui.py (refined UI without seek bar, black progress, filename display)
"""
Select an image → click Generate → display suggested tags → adjust duration (10–30s) → Play, Stop, Download temple-style BGM reflecting image.
Features:
- Suggested tags displayed as checkboxes
- Duration slider with numeric display
- Progress bar (black) for stages: Caption, Tags, Music, Download
- Display selected filename
- Play/Stop/Download buttons

Requirements:
  pip install pillow transformers torch torchvision torchaudio openai replicate pygame requests
Env vars: OPENAI_API_KEY, REPLICATE_API_TOKEN
"""
import os
import tempfile
import threading
import json
import requests
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image
from transformers import VisionEncoderDecoderModel, ViTImageProcessor, AutoTokenizer
import torch, openai, replicate, pygame

# ----- Model Setup -----
processor = ViTImageProcessor.from_pretrained("nlpconnect/vit-gpt2-image-captioning")
model = VisionEncoderDecoderModel.from_pretrained("nlpconnect/vit-gpt2-image-captioning")
device = "mps" if torch.backends.mps.is_available() else "cpu"
model.to(device)
tokenizer = AutoTokenizer.from_pretrained("nlpconnect/vit-gpt2-image-captioning")

# ----- Globals -----
audio_file = None

def select_image():
    path = filedialog.askopenfilename(filetypes=[("Images","*.jpg *.png *.jpeg")])
    if path:
        image_path.set(os.path.basename(path))
        image_fullpath.set(path)

# ----- GUI Setup -----
root = tk.Tk()
root.title("Image to BGM Generator")

# Style and init mixer
style = ttk.Style()
style.theme_use('clam')
style.configure('Black.Horizontal.TProgressbar', background='black')
pygame.mixer.init()

# Vars
image_path = tk.StringVar(value="No file selected")
image_fullpath = tk.StringVar()
status = tk.StringVar(value="Ready")
duration_var = tk.IntVar(value=30)
progress_var = tk.DoubleVar(value=0)
tag_vars = {}

# Top frame: file select
top = ttk.Frame(root, padding=10)
top.pack(fill='x')
ttk.Button(top, text="Select Image", command=select_image).grid(row=0, column=0)
ttk.Label(top, textvariable=image_path).grid(row=0, column=1, padx=5)

# Tags frame
tags_frame = ttk.LabelFrame(root, text="Suggested Tags", padding=10)
tags_frame.pack(fill='x', padx=10, pady=5)

# Duration frame
dur_frame = ttk.Frame(root, padding=10)
dur_frame.pack(fill='x')
ttk.Label(dur_frame, text="Duration (10–30s):").grid(row=0, column=0)
ttk.Scale(dur_frame, from_=10, to=30, orient='horizontal', variable=duration_var).grid(row=0, column=1, sticky='ew', padx=5)
dur_num = ttk.Label(dur_frame, text=f"{duration_var.get()}s")
dur_num.grid(row=0, column=2)
def update_dur(*_): dur_num.config(text=f"{duration_var.get()}s")
duration_var.trace_add('write', update_dur)

# Buttons frame
btn_frame = ttk.Frame(root, padding=10)
btn_frame.pack(fill='x')
btn_gen = ttk.Button(btn_frame, text="Generate", command=lambda: threading.Thread(target=on_generate, daemon=True).start())
btn_gen.grid(row=0, column=0, padx=5)
btn_play = ttk.Button(btn_frame, text="Play", command=lambda: play_audio())
btn_play.grid(row=0, column=1, padx=5)
btn_stop = ttk.Button(btn_frame, text="Stop", command=lambda: stop_audio())
btn_stop.grid(row=0, column=2, padx=5)
btn_dl = ttk.Button(btn_frame, text="Download", command=lambda: download_audio(), state='disabled')
btn_dl.grid(row=0, column=3, padx=5)

# Progress bar
pb = ttk.Progressbar(root, style='Green.Horizontal.TProgressbar', variable=progress_var, maximum=4)
pb.pack(fill='x', padx=10, pady=5)

# Status label
ttk.Label(root, textvariable=status).pack(pady=5)

# ----- Functions -----

def generate_caption(path):
    img = Image.open(path).convert('RGB')
    inputs = processor(images=img, return_tensors='pt').to(device)
    ids = model.generate(inputs['pixel_values'])
    return tokenizer.decode(ids[0], skip_special_tokens=True)


def generate_tags(caption):
    sys_msg = {'role':'system','content':'Suggest JSON with keys genre,instruments,mood'}
    usr_msg = {'role':'user','content':f"Given caption '{caption}', suggest 3 genres, 3 instruments, 3 moods as JSON."}
    res = openai.chat.completions.create(model='gpt-3.5-turbo', messages=[sys_msg,usr_msg])
    return res.choices[0].message.content.strip()

VERSION = '7a76a8258b23fae65c5a22debb8841d1d7e816b75c2f24218cd2bd8573787906'

def generate_music(prompt, duration):
    return replicate.run(f'meta/musicgen:{VERSION}', input={'prompt':prompt,'duration':duration})


def download_and_play_audio(url):
    global audio_file
    # Stage 4
    progress_var.set(3); status.set('Downloading audio')
    try:
        resp = requests.get(url, timeout=30); resp.raise_for_status()
    except Exception as e:
        messagebox.showerror('Download Error', str(e)); return
    suffix = '.mp3' if 'mpeg' in resp.headers.get('Content-Type','') else '.wav'
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    tmp.write(resp.content); tmp.close()
    audio_file = tmp.name
    # Enable download
    btn_dl.config(state='normal')
    # Play immediately
    play_audio()


def play_audio():
    if not audio_file: return
    if not pygame.mixer.get_init(): pygame.mixer.init()
    pygame.mixer.music.load(audio_file)
    pygame.mixer.music.play()
    status.set('Playing')


def stop_audio():
    if pygame.mixer.get_init(): pygame.mixer.music.stop(); status.set('Stopped')


def download_audio():
    if not audio_file: return
    dest = filedialog.asksaveasfilename(defaultextension=os.path.splitext(audio_file)[1], filetypes=[('Audio','*.mp3 *.wav')])
    if dest:
        with open(audio_file,'rb') as f, open(dest,'wb') as out: out.write(f.read()); status.set('Saved')


def on_generate():
    # Stage 1
    progress_var.set(0); status.set('Captioning')
    cap = generate_caption(image_fullpath.get())
    # Stage 2
    progress_var.set(1); status.set('Tag suggestion')
    tags_json = generate_tags(cap)
    try: tags = json.loads(tags_json)
    except: tags = {}
    # show tags
    for w in tags_frame.winfo_children(): w.destroy()
    for cat in ['genre','instruments','mood']:
        ttk.Label(tags_frame, text=cat.capitalize()+':').pack(anchor='w')
        for t in tags.get(cat,[]):
            var = tk.BooleanVar(value=True)
            tag_vars[t] = var
            ttk.Checkbutton(tags_frame, text=t, variable=var).pack(anchor='w', padx=12)
    # Stage 3
    progress_var.set(2); status.set('Generating music')
    parts = [t for t, v in tag_vars.items() if v.get()]
    prompt = f"Create a {duration_var.get()}s temple-inspired Buddhist ambient soundtrack with {' '.join(parts)} inspired by: {cap}"
    url = generate_music(prompt, duration_var.get())
    # Stage 4 & play
    download_and_play_audio(url)

# ----- Start GUI -----
root.mainloop()
