import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
import io

class ImageEditorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("画像トリミング＆透明化ツール")
        self.root.geometry("1200x700")
        self.root.resizable(True, True)
        
        self.original_image = None
        self.cropped_image = None
        self.final_image = None
        self.start_x = self.start_y = self.end_x = self.end_y = 0
        self.is_dragging = False
        
        self.setup_ui()
    
    def setup_ui(self):
        # メインフレーム
        main_frame = tk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 左側フレーム（入力）
        left_frame = tk.Frame(main_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        tk.Label(left_frame, text="ステップ1: 画像をアップロード", font=("Arial", 12, "bold")).pack()
        
        upload_btn = tk.Button(left_frame, text="📁 ファイルを選択", command=self.load_image, bg="#667eea", fg="white", padx=10, pady=5)
        upload_btn.pack(pady=10)
        
        tk.Label(left_frame, text="ステップ2: トリミング", font=("Arial", 12, "bold")).pack(pady=(15, 5))
        tk.Label(left_frame, text="キャンバス上をドラッグして領域を選択", font=("Arial", 9), fg="#666").pack()
        
        # Canvas
        self.canvas = tk.Canvas(left_frame, bg="lightgray", cursor="crosshair", height=400)
        self.canvas.pack(fill=tk.BOTH, expand=True, pady=10)
        self.canvas.bind("<Button-1>", self.on_mouse_down)
        self.canvas.bind("<B1-Motion>", self.on_mouse_move)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_up)
        
        # ボタン
        button_frame = tk.Frame(left_frame)
        button_frame.pack(pady=10)
        
        self.crop_btn = tk.Button(button_frame, text="✓ トリミングを確定", command=self.confirm_crop, bg="#667eea", fg="white", padx=10, pady=5, state=tk.DISABLED)
        self.crop_btn.pack(side=tk.LEFT, padx=5)
        
        self.reset_btn = tk.Button(button_frame, text="↺ リセット", command=self.reset, bg="#e0e0e0", padx=10, pady=5, state=tk.DISABLED)
        self.reset_btn.pack(side=tk.LEFT, padx=5)
        
        # 右側フレーム（出力）
        right_frame = tk.Frame(main_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5)
        
        tk.Label(right_frame, text="ステップ3: 透明化設定", font=("Arial", 12, "bold")).pack()
        
        tolerance_frame = tk.Frame(right_frame)
        tolerance_frame.pack(pady=10)
        
        tk.Label(tolerance_frame, text="白色透明化の許容度:").pack()
        
        slider_frame = tk.Frame(tolerance_frame)
        slider_frame.pack(pady=5)
        
        self.tolerance_slider = tk.Scale(slider_frame, from_=0, to=255, orient=tk.HORIZONTAL, length=200, command=self.on_tolerance_change, state=tk.DISABLED)
        self.tolerance_slider.set(50)
        self.tolerance_slider.pack(side=tk.LEFT, padx=5)
        
        self.tolerance_label = tk.Label(slider_frame, text="50", font=("Arial", 10, "bold"), width=5)
        self.tolerance_label.pack(side=tk.LEFT, padx=5)
        
        tk.Label(tolerance_frame, text="(値が大きいほど、より多くの白い部分が透明になります)", font=("Arial", 9), fg="#999").pack()
        
        apply_btn = tk.Button(right_frame, text="✨ 透明化を適用", command=self.apply_transparency, bg="#667eea", fg="white", padx=10, pady=5, state=tk.DISABLED)
        apply_btn.pack(pady=10)
        self.apply_btn = apply_btn
        
        tk.Label(right_frame, text="プレビュー:", font=("Arial", 11, "bold")).pack(pady=(10, 5))
        
        # プレビューCanvas
        self.preview_canvas = tk.Canvas(right_frame, bg="white", height=400)
        self.preview_canvas.pack(fill=tk.BOTH, expand=True, pady=10)
        
        download_btn = tk.Button(right_frame, text="⬇️ PNG形式でダウンロード", command=self.download, bg="#667eea", fg="white", padx=10, pady=5, state=tk.DISABLED)
        download_btn.pack(pady=10)
        self.download_btn = download_btn
    
    def load_image(self):
        file_path = filedialog.askopenfilename(filetypes=[("画像ファイル", "*.png *.jpg *.jpeg *.bmp *.gif"), ("すべてのファイル", "*.*")])
        if not file_path:
            return
        
        try:
            self.original_image = Image.open(file_path).convert("RGBA")
            self.display_image_on_canvas()
            self.crop_btn.config(state=tk.NORMAL)
            self.reset_btn.config(state=tk.NORMAL)
            self.tolerance_slider.config(state=tk.NORMAL)
            messagebox.showinfo("成功", "画像が読み込まれました")
        except Exception as e:
            messagebox.showerror("エラー", f"画像の読み込みに失敗しました: {e}")
    
    def display_image_on_canvas(self):
        if not self.original_image:
            return
        
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        if canvas_width <= 1 or canvas_height <= 1:
            self.root.update()
            canvas_width = self.canvas.winfo_width()
            canvas_height = self.canvas.winfo_height()
        
        img_ratio = self.original_image.width / self.original_image.height
        canvas_ratio = canvas_width / canvas_height
        
        if img_ratio > canvas_ratio:
            display_width = canvas_width
            display_height = int(canvas_width / img_ratio)
        else:
            display_height = canvas_height
            display_width = int(canvas_height * img_ratio)
        
        self.display_image = self.original_image.resize((display_width, display_height), Image.Resampling.LANCZOS)
        self.photo = ImageTk.PhotoImage(self.display_image)
        
        self.canvas.delete("all")
        self.canvas.create_image(canvas_width // 2, canvas_height // 2, image=self.photo)
        
        self.scale_x = self.original_image.width / display_width
        self.scale_y = self.original_image.height / display_height
        self.offset_x = (canvas_width - display_width) // 2
        self.offset_y = (canvas_height - display_height) // 2
    
    def on_mouse_down(self, event):
        self.is_dragging = True
        self.start_x = event.x
        self.start_y = event.y
    
    def on_mouse_move(self, event):
        if not self.is_dragging:
            return
        
        self.end_x = event.x
        self.end_y = event.y
        
        self.display_image_on_canvas()
        
        # 選択領域を描画
        self.canvas.create_rectangle(self.start_x, self.start_y, self.end_x, self.end_y, outline="#667eea", width=2)
        self.canvas.create_rectangle(self.start_x + 1, self.start_y + 1, self.end_x - 1, self.end_y - 1, outline="#667eea", width=1)
    
    def on_mouse_up(self, event):
        self.is_dragging = False
    
    def confirm_crop(self):
        width = abs(self.end_x - self.start_x)
        height = abs(self.end_y - self.start_y)
        
        if width < 10 or height < 10:
            messagebox.showwarning("警告", "もっと大きい領域を選択してください")
            return
        
        x = int((min(self.start_x, self.end_x) - self.offset_x) * self.scale_x)
        y = int((min(self.start_y, self.end_y) - self.offset_y) * self.scale_y)
        w = int(width * self.scale_x)
        h = int(height * self.scale_y)
        
        self.cropped_image = self.original_image.crop((x, y, x + w, y + h))
        self.apply_btn.config(state=tk.NORMAL)
        self.download_btn.config(state=tk.NORMAL)
        
        self.apply_transparency()
        messagebox.showinfo("成功", "トリミングが確定されました")
    
    def apply_transparency(self):
        if not self.cropped_image:
            return
        
        self.final_image = self.cropped_image.copy()
        pixels = self.final_image.load()
        tolerance = self.tolerance_slider.get()
        threshold = 255 - tolerance
        
        for y in range(self.final_image.height):
            for x in range(self.final_image.width):
                r, g, b, a = self.final_image.getpixel((x, y))
                if r > threshold and g > threshold and b > threshold:
                    pixels[x, y] = (r, g, b, 0)
        
        # プレビュー表示
        preview_width = self.preview_canvas.winfo_width()
        preview_height = self.preview_canvas.winfo_height()
        
        if preview_width <= 1 or preview_height <= 1:
            self.root.update()
            preview_width = self.preview_canvas.winfo_width()
            preview_height = self.preview_canvas.winfo_height()
        
        img_ratio = self.final_image.width / self.final_image.height
        canvas_ratio = preview_width / preview_height
        
        if img_ratio > canvas_ratio:
            display_width = preview_width
            display_height = int(preview_width / img_ratio)
        else:
            display_height = preview_height
            display_width = int(preview_height * img_ratio)
        
        preview_image = self.final_image.resize((display_width, display_height), Image.Resampling.LANCZOS)
        self.preview_photo = ImageTk.PhotoImage(preview_image)
        
        self.preview_canvas.delete("all")
        self.preview_canvas.create_image(preview_width // 2, preview_height // 2, image=self.preview_photo)
        self.tolerance_label.config(text=str(tolerance))
    
    def download(self):
        if not self.final_image:
            messagebox.showwarning("警告", "先に透明化を適用してください")
            return
        
        file_path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG ファイル", "*.png")])
        if file_path:
            try:
                self.final_image.save(file_path, "PNG")
                messagebox.showinfo("成功", f"ファイルを保存しました:\n{file_path}")
            except Exception as e:
                messagebox.showerror("エラー", f"保存に失敗しました: {e}")
    
    def reset(self):
        self.original_image = None
        self.cropped_image = None
        self.final_image = None
        self.canvas.delete("all")
        self.preview_canvas.delete("all")
        self.crop_btn.config(state=tk.DISABLED)
        self.reset_btn.config(state=tk.DISABLED)
        self.apply_btn.config(state=tk.DISABLED)
        self.download_btn.config(state=tk.DISABLED)
        self.tolerance_slider.config(state=tk.DISABLED)
    
    def on_tolerance_change(self, value):
        self.tolerance_label.config(text=value)

if __name__ == "__main__":
    root = tk.Tk()
    app = ImageEditorApp(root)
    root.mainloop()
