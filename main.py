import tkinter as tk
from tkinter import filedialog, messagebox
import os
import pandas as pd
import numpy as np
import threading
from tkinter import ttk
from Visual import pilih_area_klik
from Visualize import tampilkan_peta_cartopy
from processing import (
    load_and_clean_data,
    filter_by_area,
    filter_by_depth,
    calculate_tf,
    generate_grid_centers,
    compute_grid_z,
    perform_smoothing
)


class SeismicApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Smoothing Seismicity")
        self.root.geometry("800x700")
        self.root.configure(bg="#f0f4f8")
        self.label_periode = None

        # === Scrollable Canvas ===
        canvas = tk.Canvas(root, bg="#f0f4f8", highlightthickness=0)
        scrollbar = tk.Scrollbar(root, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        self.container = tk.Frame(canvas, bg="#f0f4f8")
        window_id = canvas.create_window((0, 0), window=self.container, anchor="nw")

        def on_canvas_resize(event):
            canvas.itemconfig(window_id, width=event.width)

        canvas.bind("<Configure>", on_canvas_resize)

        def on_configure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))

        self.container.bind("<Configure>", on_configure)

        # === Fonts ===
        self.font_default = ("Segoe UI", 10)
        self.font_title = ("Segoe UI", 16, "bold")

        # === Header ===
        header_frame = tk.Frame(self.container, bg="#d6eaff", bd=1, relief="ridge")
        header_frame.pack(fill="x", pady=(0, 5))
        tk.Label(header_frame, text="🌍 Smoothing Seismicity", font=self.font_title, bg="#d6eaff", fg="#103e70").pack(pady=(10, 0))
        tk.Label(header_frame, text="Created by Ardi - Version 1.0", font=("Segoe UI", 10, "italic"), fg="#444", bg="#d6eaff").pack(pady=(0, 10))

        # === File Input ===
        frame_file = tk.LabelFrame(self.container, text="Unggah File (.xlsx/.csv/.dat)", font=self.font_default, bg="#ffffff")
        frame_file.pack(fill="x", padx=20, pady=5)
        file_inner = tk.Frame(frame_file, bg="#ffffff")
        file_inner.pack(padx=10, pady=5, fill="x")

        self.file_label = tk.Label(file_inner, text="Belum ada file dipilih", bg="#ffffff", font=self.font_default)
        self.file_label.pack(side="left", padx=5)

        btn_browse = tk.Button(file_inner, text="📁 Pilih File", font=self.font_default, command=self.pilih_file, bg="#e0e0e0")
        btn_browse.pack(side="right", padx=5)

        tk.Label(file_inner, text="Kolom & urutan WAJIB: Tahun, Latitude, Longitude, Magnitudo, Kedalaman",
                 font=("Segoe UI", 9, "italic"), bg="#ffffff", fg="#666", anchor="w", justify="left").pack(padx=5, pady=(5, 0), fill="x")

        # === Peta Area Klik ===
        btn_pilih_area = tk.Button(self.container, text="🗺️ Pilih Area dari Peta", command=self.klik_area_peta, bg="#ffe082", font=self.font_default)
        btn_pilih_area.pack(pady=(5, 5))

        self.preview_label = tk.Label(self.container, text="📋 Preview data akan muncul di sini.", justify="left", font=("Courier New", 9),
                                      bg="#ffffff", anchor="w")
        self.preview_label.pack(padx=20, pady=(0, 10), fill="x")
        
        # === Filter Periode Global ===
        frame_period_filter = tk.Frame(self.container, bg="#f0f4f8")
        frame_period_filter.pack(padx=20, pady=(5, 0), fill="x")

        self.use_period_filter = tk.BooleanVar(value=False)

        chk_btn = tk.Checkbutton(
            frame_period_filter,
            text="Gunakan Rentang Tahun",
            variable=self.use_period_filter,
            onvalue=True,
            offvalue=False,
            bg="#f0f4f8",
            font=self.font_default,
            command=self.toggle_period_entry
        )
        chk_btn.pack(side="left")

        tk.Label(frame_period_filter, text="Dari", bg="#f0f4f8", font=self.font_default).pack(side="left", padx=(10, 2))
        self.period_start_entry = tk.Entry(frame_period_filter, width=6, font=self.font_default, justify="center")
        self.period_start_entry.insert(0, "2000")
        self.period_start_entry.pack(side="left")

        tk.Label(frame_period_filter, text="sampai", bg="#f0f4f8", font=self.font_default).pack(side="left", padx=(5, 2))
        self.period_end_entry = tk.Entry(frame_period_filter, width=6, font=self.font_default, justify="center")
        self.period_end_entry.insert(0, "2024")
        self.period_end_entry.pack(side="left")

        # === Batas Kedalaman ===
        frame_depth = tk.Frame(self.container, bg="#f0f4f8")
        frame_depth.pack(padx=20, fill="x")
        tk.Label(frame_depth, text="Batas Kedalaman (km):", font=self.font_default, bg="#f0f4f8").pack(side="left")
        self.depth_entry = tk.Entry(frame_depth, width=20, font=self.font_default)
        self.depth_entry.insert(0, "0 - 70")
        self.depth_entry.pack(side="left", padx=10)
        
        # === Ukuran Grid (°) ===
        frame_grid = tk.Frame(self.container, bg="#f0f4f8")
        frame_grid.pack(padx=20, pady=(5, 0), fill="x")

        tk.Label(frame_grid, text="Ukuran Grid (°):", font=self.font_default, bg="#f0f4f8").pack(side="left")

        self.grid_entry = tk.Entry(frame_grid, width=10, font=self.font_default, justify="center")
        self.grid_entry.insert(0, "0.1")  # nilai default
        self.grid_entry.pack(side="left", padx=10)

        # === Parameter Input ===
        self.frame_dynamic = tk.LabelFrame(self.container, text="Parameter Input (Periode)", font=self.font_default, bg="#ffffff")
        self.frame_dynamic.pack(fill="both", padx=20, pady=10, expand=True)

        self.period_entries = []
        tk.Button(self.frame_dynamic, text="➕ Tambah Periode", command=self.tambah_periode, bg="#d2e3fc", font=self.font_default).pack(pady=5)

        self.frame_table = tk.Frame(self.frame_dynamic, bg="#ffffff")
        self.frame_table.pack()
        
        self.btn_reset_periode = tk.Button(
            self.frame_dynamic,
            text="🔄 Reset Semua Periode",
            font=self.font_default,
            bg="#fff3e0",
            command=self.reset_semua_periode
        )
        self.btn_reset_periode.pack(pady=(0, 5))
        self.btn_reset_periode.pack_forget()

        # === Bandwidth ===
        frame_band = tk.Frame(self.frame_dynamic, bg="#eaf2ff", bd=1, relief="groove")
        frame_band.pack(pady=20, padx=10, fill="x")
        tk.Label(frame_band, text="🌐 Masukkan nilai Bandwidth (km):", bg="#eaf2ff", font=("Segoe UI", 10, "bold")).pack(pady=(10, 5))
        self.bandwidth_entry = tk.Entry(frame_band, width=40, font=("Segoe UI", 10), justify="center")
        self.bandwidth_entry.insert(0, "25")
        self.bandwidth_entry.pack(pady=(0, 10))

        tk.Button(self.container, text="🚀 Proses Smoothing", command=self.proses, font=self.font_default, bg="#a5d6a7").pack(pady=15)

        # === Area Log Output (Terminal-style) ===
        log_section = tk.LabelFrame(self.container, text="🖥️ Terminal", font=self.font_default, bg="#ffffff")
        log_section.pack(padx=20, pady=(0, 10), fill="both", expand=True)

        frame_log = tk.Frame(log_section, bg="#ffffff")
        frame_log.pack(fill="both", expand=True)

        scrollbar = tk.Scrollbar(frame_log)
        scrollbar.pack(side="right", fill="y")

        self.log_output = tk.Text(
            frame_log,
            height=10,
            bg="#fdfdfd",
            font=("Courier New", 9),
            wrap="word",
            yscrollcommand=scrollbar.set
        )
        self.log_output.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=self.log_output.yview)

        self.log_output.bind("<MouseWheel>", lambda e: self.log_output.yview_scroll(int(-1*(e.delta/120)), "units"))
        
        #Clear log
        btn_clear_log = tk.Button(
            self.container,
            text="🧹 Bersihkan",
            font=self.font_default,
            bg="#ffcdd2",
            command=self.clear_log
        )
        btn_clear_log.pack(pady=(0, 20))
        
    def clear_log(self):
        self.log_output.delete("1.0", tk.END)

    def pilih_file(self):
        filepath = filedialog.askopenfilename(filetypes=[
                        ("Supported files", "*.xlsx *.csv *.dat"),
                        ("Excel", "*.xlsx"),
                        ("CSV", "*.csv"),
                        ("DAT", "*.dat"),
                    ])
        if filepath:
            self.filepath = filepath
            self.file_label.config(text=os.path.basename(filepath))
            try:
                df = load_and_clean_data(filepath)
                self.df_raw = df
                preview = df.head(5).to_string(index=False)
                self.preview_label.config(text=f"📋 Preview Data:\n{preview}")
            except Exception as e:
                messagebox.showerror("Format File Tidak Valid", f"{e}")
        else:
            messagebox.showwarning("Peringatan", "File tidak dipilih!")

    def klik_area_peta(self):
        result = pilih_area_klik()
        if result:
            lat_min, lat_max, lon_min, lon_max = result
            self.batas_koordinat = {
                "lat_min": lat_min,
                "lat_max": lat_max,
                "lon_min": lon_min,
                "lon_max": lon_max
            }
            messagebox.showinfo("Area Dipilih", f"Lat: {lat_min:.2f}–{lat_max:.2f} | Lon: {lon_min:.2f}–{lon_max:.2f}")
        else:
            messagebox.showwarning("Batal", "Belum memilih area.")
            
    def toggle_period_entry(self):
        state = tk.NORMAL if self.use_period_filter.get() else tk.DISABLED
        self.period_start_entry.config(state=state)
        self.period_end_entry.config(state=state)

    def tambah_periode(self):
        if self.label_periode is None:
            self.label_periode = tk.Frame(self.frame_table, bg="#ffffff")
            self.label_periode.pack(pady=(5, 3))
            headers = ["Tahun Awal", "Tahun Akhir", "Mc", "b-value", "Aksi"]
            for i, header in enumerate(headers):
                tk.Label(self.label_periode, text=header, width=12, font=("Segoe UI", 10, "bold"),
                        bg="#ffffff", anchor="center").grid(row=0, column=i, padx=5, pady=2)

        row_frame = tk.Frame(self.frame_table, bg="#ffffff")
        row_frame.pack(pady=2)

        entry_start = tk.Entry(row_frame, width=12, font=self.font_default, justify="center")
        entry_start.grid(row=0, column=0, padx=5)
        entry_start.insert(0, "2000")

        entry_end = tk.Entry(row_frame, width=12, font=self.font_default, justify="center")
        entry_end.grid(row=0, column=1, padx=5)
        entry_end.insert(0, "2024")

        entry_mc = tk.Entry(row_frame, width=12, font=self.font_default, justify="center")
        entry_mc.grid(row=0, column=2, padx=5)
        entry_mc.insert(0, "4.5")

        entry_b = tk.Entry(row_frame, width=12, font=self.font_default, justify="center")
        entry_b.grid(row=0, column=3, padx=5)
        entry_b.insert(0, "1.0")

        # Tambahkan entri ke list DULU sebelum hitung tombol hapus
        self.period_entries.append((entry_start, entry_end, entry_mc, entry_b))
        self.update_reset_button()

        # Tombol hapus, hanya ditampilkan jika ada lebih dari 1 baris
        if len(self.period_entries) > 1:
            btn_hapus = tk.Button(
                row_frame, text="🗑️ Hapus", font=("Segoe UI", 9), bg="#ffcdd2", width=10,
                command=lambda: self.hapus_periode(row_frame, (entry_start, entry_end, entry_mc, entry_b))
            )
            btn_hapus.grid(row=0, column=4, padx=5)

    def hapus_periode(self, frame, entry_tuple):
        frame.destroy()
        if entry_tuple in self.period_entries:
            self.period_entries.remove(entry_tuple)

        # Hapus header jika semua baris dihapus
        if len(self.period_entries) == 0 and self.label_periode:
            self.label_periode.destroy()
            self.label_periode = None

        self.update_reset_button()
        
    def reset_semua_periode(self):
        for entry in list(self.period_entries):
            self.hapus_periode(entry[0].master, entry)
            
    def update_reset_button(self):
        if len(self.period_entries) >= 2:
            self.btn_reset_periode.pack(pady=(0, 5))
        else:
            self.btn_reset_periode.pack_forget()

    def proses(self):
        if not hasattr(self, 'filepath') or not hasattr(self, 'batas_koordinat'):
            messagebox.showwarning("⚠️", "Lengkapi input file dan area terlebih dahulu.")
            return
        self.log_output.delete("1.0", tk.END)
        self.show_loading("⏳ Proses smoothing sedang berjalan...")

        thread = threading.Thread(target=self._do_smoothing)
        thread.start()

    def _do_smoothing(self):
        try:
            # Logging real-time ke GUI
            def log_realtime(msg):
                self.log_output.insert(tk.END, msg + "\n")
                self.log_output.see(tk.END)
                self.root.update_idletasks()

            df = load_and_clean_data(self.filepath)
            df_area = filter_by_area(df, self.batas_koordinat)
            
            if self.use_period_filter.get():
                tahun_awal = int(self.period_start_entry.get())
                tahun_akhir = int(self.period_end_entry.get())
                df_area = df_area[(df_area["Tahun"] >= tahun_awal) & (df_area["Tahun"] <= tahun_akhir)]
                log_realtime(f"📅 Filter tahun global diterapkan: {tahun_awal} – {tahun_akhir}")
            else:
                log_realtime("📅 Filter tahun global tidak digunakan — seluruh data diproses.")

            min_d, max_d = [float(d.strip()) for d in self.depth_entry.get().split('-')]
            df_area = filter_by_depth(df_area, min_d, max_d)

            periode_list = []
            for s, e, mc, b in self.period_entries:
                periode = (int(s.get()), int(e.get()))
                mc_val = float(mc.get())
                b_val = float(b.get())
                periode_list.append({'periode': periode, 'Mc': mc_val, 'b': b_val})

            # Hitung TF dengan logging ke GUI
            tf_value = calculate_tf(periode_list, log_func=log_realtime)

            step = float(self.grid_entry.get())
            if step <= 0 or step > 5:
                messagebox.showwarning("❗ Ukuran Grid Tidak Valid", "Ukuran grid harus antara 0.01 hingga 5 derajat.")
                self.close_loading()
                return

            lat = np.arange(self.batas_koordinat['lat_min'], self.batas_koordinat['lat_max'] + step, step)
            lon = np.arange(self.batas_koordinat['lon_min'], self.batas_koordinat['lon_max'] + step, step)

            # Buat titik tengah dan nilai grid
            grid_centers = generate_grid_centers(lat, lon)
            grid_z = compute_grid_z(df_area, lat, lon, tf_value, log_func=log_realtime)
            grid_values = grid_z.flatten().tolist()

            grid_centers_latlon = [
                ((lon[j] + lon[j + 1]) / 2, (lat[i] + lat[i + 1]) / 2)
                for i in range(len(lat) - 1) for j in range(len(lon) - 1)
            ]

            bandwidths = [int(b.strip()) for b in self.bandwidth_entry.get().split(',') if b.strip()]

            result_dict = perform_smoothing(grid_centers, grid_values, bandwidths, log_func=log_realtime)

            self.close_loading()

            for band, vals in result_dict.items():
                tampilkan_peta_cartopy(grid_centers_latlon, vals, band)
                self.log_output.insert(tk.END, f"Selesai smoothing untuk bandwidth {band} km.\n")
                self.log_output.see(tk.END)

            messagebox.showinfo("Selesai", "Smoothing berhasil! Peta telah ditampilkan.")

        except Exception as e:
            self.close_loading()
            self.log_output.insert(tk.END, f"[Error] {e}\n")
            self.log_output.see(tk.END)
            messagebox.showerror("Error", f"Terjadi kesalahan:\n{e}")


    def tambah_periode(self):
        if len(self.period_entries) == 0:
            label_frame = tk.Frame(self.frame_table, bg="#ffffff")
            label_frame.pack(pady=(5, 3))
            headers = ["Tahun Awal", "Tahun Akhir", "Mc", "b-value", "Aksi"]
            for i, header in enumerate(headers):
                tk.Label(label_frame, text=header, width=12, font=("Segoe UI", 10, "bold"),
                        bg="#ffffff", anchor="center").grid(row=0, column=i, padx=5, pady=2)

        row_frame = tk.Frame(self.frame_table, bg="#ffffff")
        row_frame.pack(pady=2)

        entry_start = tk.Entry(row_frame, width=12, font=self.font_default, justify="center")
        entry_start.grid(row=0, column=0, padx=5)

        entry_end = tk.Entry(row_frame, width=12, font=self.font_default, justify="center")
        entry_end.grid(row=0, column=1, padx=5)

        entry_mc = tk.Entry(row_frame, width=12, font=self.font_default, justify="center")
        entry_mc.grid(row=0, column=2, padx=5)

        entry_b = tk.Entry(row_frame, width=12, font=self.font_default, justify="center")
        entry_b.grid(row=0, column=3, padx=5)

        btn_hapus = tk.Button(
            row_frame, text="🗑️ Hapus", font=("Segoe UI", 9), bg="#ffcdd2", width=10,
            command=lambda: self.hapus_periode(row_frame, (entry_start, entry_end, entry_mc, entry_b))
        )
        btn_hapus.grid(row=0, column=4, padx=5)

        self.period_entries.append((entry_start, entry_end, entry_mc, entry_b))

    def show_loading(self, pesan="⏳ Sedang memproses..."):
        self.loading_win = tk.Toplevel(self.root)
        self.loading_win.title("Mohon Tunggu")
        self.loading_win.configure(bg="#fefefe")
        self.loading_win.resizable(False, False)
        self.loading_win.transient(self.root)
        self.loading_win.grab_set()

        # Ukuran jendela loading dan posisi di tengah
        width, height = 320, 120
        x = self.root.winfo_x() + (self.root.winfo_width() // 2) - (width // 2)
        y = self.root.winfo_y() + (self.root.winfo_height() // 2) - (height // 2)
        self.loading_win.geometry(f"{width}x{height}+{x}+{y}")

        # Pesan utama
        tk.Label(self.loading_win, text=pesan, font=("Segoe UI", 11, "bold"), bg="#fefefe", fg="#444").pack(pady=(15, 10))

        # Progress Bar animasi (mode: indeterminate)
        self.progress = ttk.Progressbar(self.loading_win, mode="indeterminate", length=250)
        self.progress.pack(pady=(0, 20))
        self.progress.start(10)  # Kecepatan animasi

        self.loading_win.update()

    def close_loading(self):
        if hasattr(self, 'progress'):
            self.progress.stop()
        if hasattr(self, 'loading_win') and self.loading_win.winfo_exists():
            self.loading_win.destroy()

# === Jalankan Aplikasi ===
if __name__ == "__main__":
    root = tk.Tk()
    app = SeismicApp(root)
    root.mainloop()
