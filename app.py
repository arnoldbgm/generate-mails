# app_ctk.py
import threading
import tkinter.messagebox as mbox
import customtkinter as ctk
import main  # usa tu main.py existente

APP_TITLE = "Generar .EML — MOLY-COP"

def run_job(btn: ctk.CTkButton, bar: ctk.CTkProgressBar):
    try:
        btn.configure(state="disabled", text="Generando…")
        bar.grid(row=2, column=0, padx=20, pady=(6, 14), sticky="ew")
        bar.start()
        main.generar_emails()
        mbox.showinfo("Completado", "✅ .EML generados en la carpeta 'output/'.")
    except Exception as e:
        mbox.showerror("Error", f"Ocurrió un problema:\n{e}")
    finally:
        bar.stop()
        bar.grid_forget()
        btn.configure(state="normal", text="Generar correos .EML")

def on_click(btn: ctk.CTkButton, bar: ctk.CTkProgressBar):
    if not mbox.askyesno("Confirmación", "¿Deseas generar los .EML ahora?"):
        return
    threading.Thread(target=run_job, args=(btn, bar), daemon=True).start()

def main_app():
    ctk.set_appearance_mode("dark")       # "light" | "dark" | "system"
    ctk.set_default_color_theme("blue")   # "blue" | "green" | "dark-blue"

    app = ctk.CTk()
    app.title(APP_TITLE)
    app.geometry("400x180")
    app.resizable(False, False)

    frame = ctk.CTkFrame(app, corner_radius=12)
    frame.pack(fill="both", expand=True, padx=16, pady=16)

    title = ctk.CTkLabel(frame, text="Generador de correos .EML", font=ctk.CTkFont(size=18, weight="bold"))
    title.grid(row=0, column=0, padx=20, pady=(18, 6), sticky="w")

    subtitle = ctk.CTkLabel(frame, text="Usará rutas fijas: data/ • templates/ • output/", font=ctk.CTkFont(size=12))
    subtitle.grid(row=1, column=0, padx=20, pady=(0, 8), sticky="w")

    btn = ctk.CTkButton(frame, text="Generar correos .EML", height=40, width=240)
    btn.grid(row=3, column=0, padx=20, pady=(6, 16))
    bar = ctk.CTkProgressBar(frame, mode="indeterminate")
    bar.grid_forget()

    btn.configure(command=lambda: on_click(btn, bar))

    frame.grid_columnconfigure(0, weight=1)
    app.mainloop()

if __name__ == "__main__":
    main_app()
