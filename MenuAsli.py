import tkinter as tk
from tkinter import messagebox, simpledialog, Toplevel
from tkinter.constants import *
from PIL import Image, ImageTk 
import os 
import qrcode 
import io 
import csv 
import datetime 
import pandas as pd # Digunakan untuk Boss Report

# =================================================================
# DATA APLIKASI & KONFIGURASI
# =================================================================

# Database Menu (Simulasi)
InfoMenu = [
    {"id": 1, "nama": "Matcha", "gambar": "img/matcha.jpg", "harga": 20000, "kategori": "Minuman"},
    {"id": 2, "nama": "Lemonade", "gambar": "img/lemonade.jpg", "harga": 18000, "kategori": "Minuman"},
    {"id": 3, "nama": "Mango Smoothie", "gambar": "img/mango_smoothie.jpg", "harga": 22000, "kategori": "Minuman"},
    {"id": 4, "nama": "Ice Mochi", "gambar": "img/ice_mochi.jpg", "harga": 22000, "kategori": "Dessert"},
    {"id": 5, "nama": "Tiramisu", "gambar": "img/tiramisu.jpg", "harga": 30000, "kategori": "Dessert"},
]
NEXT_MENU_ID = 6

# Akun Login (Simulasi)
USER_ACCOUNTS = {
    "admin": {"pass": "admin123", "role": "Admin"},
    "kasir": {"pass": "kasir123", "role": "Kasir"},
    "waiter": {"pass": "waiter123", "role": "Waiter"},
    "boss": {"pass": "boss123", "role": "Boss"}
}

IMGKATEGORI = ["Semua", "Minuman", "Dessert"]

# =================================================================
# FUNGSI GLOBAL PEMBANTU
# =================================================================

def format_rupiah(angka):
    """Mengubah angka integer menjadi format Rupiah."""
    return f"Rp {angka:,}".replace(',', '.')

def LoadGambar(gambar, size=(120, 120)):
    """Memuat gambar."""
    try:
        base_dir = os.path.dirname(os.path.abspath(__file__)) 
        full_path = os.path.join(base_dir, gambar)
        img = Image.open(full_path)
        img = img.resize(size, Image.Resampling.LANCZOS)
        return ImageTk.PhotoImage(img)
    except FileNotFoundError:
        # Jika gambar tidak ditemukan, gunakan placeholder/default
        return None
    except Exception as e:
        return None

def GenerateQR(data, size=200):
    """Menghasilkan QR code dari data teks."""
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill='black', back_color='white')
    img = img.resize((size, size), Image.Resampling.LANCZOS)
    bio = io.BytesIO()
    img.save(bio, format='PNG')
    bio.seek(0)
    return ImageTk.PhotoImage(Image.open(bio))

def AddToCart(cart, item_data):
    """Menambahkan item ke keranjang atau menambah jumlahnya jika sudah ada."""
    for item in cart:
        if item['id'] == item_data['id']:
            item['jumlah'] += 1
            return
    # Jika item belum ada di keranjang, tambahkan dengan jumlah 1
    new_item = item_data.copy()
    new_item['jumlah'] = 1
    cart.append(new_item)

def LogSales(order_data):
    """Mencatat data penjualan ke sales_data.csv."""
    timestamp = datetime.datetime.now().isoformat() 
    
    try: 
        with open('sales_data.csv', mode='a', newline='', encoding='utf-8') as file: 
            writer = csv.writer(file) 
            if file.tell() == 0: 
                writer.writerow(['timestamp', 'total_harga', 'payment_method', 'item_details', 'nama_pelanggan', 'no_meja']) 
            
            item_details = "; ".join([f"{item['nama']} ({item['jumlah']}x)" for item in order_data['cart']])

            writer.writerow([
                timestamp, 
                order_data['total_harga'], 
                order_data['payment_method'], 
                item_details, 
                order_data['nama_pelanggan'], 
                order_data['no_meja']
            ]) 
        return True
    except Exception as e: 
        print(f"Error mencatat data penjualan: {e}") 
        return False

# =================================================================
# CLASS APLIKASI UTAMA (CONTROLLER)
# =================================================================
 
class Aplikasi(tk.Tk): 
    def __init__(self, *args, **kwargs): 
        tk.Tk.__init__(self, *args, **kwargs) 
        self.title("Cafe IKO - Point of Sales") 
        self.geometry("1080x720") 
        self.cart = []
        self.nama_pelanggan = "Anonim" 
        self.no_meja = "TakeAway"
        self.current_user_role = None

        # LIST BARU: Menyimpan pesanan yang belum dibayar (untuk Waiter/Kasir)
        # Format: {'id': 1, 'nama_pelanggan': 'Risa', 'no_meja': 'M05', 'total_harga': 50000, 'cart': [...]}
        self.active_orders = [] 
        self.next_order_id = 1 
 
        container = tk.Frame(self) 
        container.pack(side="top", fill="both", expand=True) 
        container.grid_rowconfigure(0, weight=1) 
        container.grid_columnconfigure(0, weight=1) 
 
        self.frames = {} 
 
        # Daftarkan SEMUA halaman
        for F in (HalamanLogin, HalamanMenu, HalamanOrder, HalamanPembayaran, HalamanAdminMenu, HalamanKasir, HalamanWaiter, HalamanBoss): 
            page_name = F.__name__ 
            frame = F(parent=container, controller=self) 
            self.frames[page_name] = frame 
            frame.grid(row=0, column=0, sticky="nsew") 
 
        self.show_frame("HalamanLogin") # Mulai dari Login
 
    def show_frame(self, page_name): 
        frame = self.frames[page_name] 
        
        # Logika Update Konten
        if page_name == "HalamanOrder": 
            frame.update_cart_display() 
        elif page_name == "HalamanPembayaran":
            total_harga = sum(item['harga'] * item['jumlah'] for item in self.cart)
            frame.set_payment_data(total_harga, self.nama_pelanggan, self.no_meja) 
        elif page_name == "HalamanAdminMenu":
            frame.update_menu_display()
        elif page_name == "HalamanWaiter":
            frame.update_orders_display()
        elif page_name == "HalamanKasir":
            frame.update_payment_list()
        
        frame.tkraise() 

    def create_new_order(self, total_harga):
        """Membuat pesanan baru yang akan dilihat oleh Waiter/Kasir."""
        new_order = {
            'id': self.next_order_id,
            'nama_pelanggan': self.nama_pelanggan,
            'no_meja': self.no_meja,
            'total_harga': total_harga,
            'cart': [item.copy() for item in self.cart], # Salin keranjang
            'status': 'Menunggu Pembayaran'
        }
        self.active_orders.append(new_order)
        self.next_order_id += 1
        return new_order
    
    def logout(self):
        """Meriset data sesi dan kembali ke halaman login."""
        self.cart.clear()
        self.nama_pelanggan = "Anonim"
        self.no_meja = "TakeAway"
        self.current_user_role = None
        self.show_frame("HalamanLogin")

# =================================================================
# CLASS HALAMAN LOGIN
# =================================================================

class HalamanLogin(tk.Frame):
    def __init__(self, parent, controller):
        tk.Frame.__init__(self, parent)
        self.controller = controller
        
        # --- Desain Login ---
        FrameLogin = tk.Frame(self, padx=50, pady=50, bd=2, relief=RAISED)
        FrameLogin.place(relx=0.5, rely=0.5, anchor=CENTER)

        tk.Label(FrameLogin, text="CAFE IKO - LOGIN", font=("Arial", 20, "bold")).pack(pady=10)
        
        # Username
        tk.Label(FrameLogin, text="Username:", font=("Arial", 14)).pack(pady=5)
        self.username_entry = tk.Entry(FrameLogin, font=("Arial", 14))
        self.username_entry.pack(pady=5, padx=20)

        # Password
        tk.Label(FrameLogin, text="Password:", font=("Arial", 14)).pack(pady=5)
        self.password_entry = tk.Entry(FrameLogin, font=("Arial", 14), show="*")
        self.password_entry.pack(pady=5, padx=20)
        
        # Tombol
        tk.Button(FrameLogin, text="LOGIN", command=self.attempt_login, bg="#4CAF50", fg="white", font=("Arial", 16, "bold"), width=15).pack(pady=20)
        
        # Tombol untuk Pelanggan (bypass login)
        tk.Button(FrameLogin, text="MASUK SEBAGAI PELANGGAN", command=self.login_as_customer, font=("Arial", 12)).pack(pady=10)

    def attempt_login(self):
        user = self.username_entry.get()
        password = self.password_entry.get()
        
        if user in USER_ACCOUNTS and USER_ACCOUNTS[user]['pass'] == password:
            role = USER_ACCOUNTS[user]['role']
            self.controller.current_user_role = role
            
            messagebox.showinfo("Login Sukses", f"Selamat datang, {role}!")
            
            # Reset fields
            self.username_entry.delete(0, END)
            self.password_entry.delete(0, END)
            
            # Arahkan ke dashboard yang sesuai
            if role == "Admin":
                self.controller.show_frame("HalamanAdminMenu")
            elif role == "Kasir":
                self.controller.show_frame("HalamanKasir")
            elif role == "Waiter":
                self.controller.show_frame("HalamanWaiter")
            elif role == "Boss":
                self.controller.show_frame("HalamanBoss")
            
        else:
            messagebox.showerror("Login Gagal", "Username atau Password salah.")

    def login_as_customer(self):
        """Masuk langsung ke Menu sebagai Pelanggan."""
        self.controller.current_user_role = "Customer"
        self.controller.show_frame("HalamanMenu")


# =================================================================
# CLASS HALAMAN MENU (CUSTOMER)
# =================================================================
 
class HalamanMenu(tk.Frame): 
    # ... (Struktur Halaman Menu sama seperti sebelumnya, dengan minor adjustment)
    def __init__(self, parent, controller): 
        tk.Frame.__init__(self, parent) 
        self.controller = controller 
        self.ImgRefren = []
        self.filter_category = tk.StringVar(value="Semua") 
        self.filter_buttons = {} 
        self.current_cols = 4 
         
        # --- Judul ---
        FrameJudul = tk.Frame(self) 
        FrameJudul.pack(side=TOP, fill=X) 
        tk.Label(FrameJudul, text="MENU CAFE IKO", font=("Arial", 24, "bold"), fg="#4CAF50").pack(pady=20, padx=20) 
 
        # --- Input Meja ---
        FrameMejaContainer = tk.Frame(self)
        FrameMejaContainer.pack(side=TOP, fill=X, pady=5) 

        FrameMeja = tk.Frame(FrameMejaContainer)
        FrameMeja.pack(pady=5)
        
        tk.Label(FrameMeja, text="Nama:", font=("Arial", 12)).pack(side=LEFT, padx=5)
        self.EntryNama = tk.Entry(FrameMeja, font=("Arial", 12), width=15)
        self.EntryNama.insert(0, self.controller.nama_pelanggan)
        self.EntryNama.pack(side=LEFT, padx=5)
        
        tk.Label(FrameMeja, text="Meja:", font=("Arial", 12)).pack(side=LEFT, padx=5)
        self.EntryMeja = tk.Entry(FrameMeja, font=("Arial", 12), width=10)
        self.EntryMeja.insert(0, self.controller.no_meja)
        self.EntryMeja.pack(side=LEFT, padx=5)
        
        tk.Button(FrameMeja, 
               text="Pesan/Update Meja",
               command=self.update_pelanggan,
               bg="#007BFF", fg="white", font=("Arial", 12, "bold")
               ).pack(side=LEFT, padx=10)
        
        self.LabelStatusMeja = tk.Label(FrameMejaContainer, text=f"Saat ini: {self.controller.nama_pelanggan} @ Meja {self.controller.no_meja}", font=("Arial", 10, "italic"))
        self.LabelStatusMeja.pack(pady=5)

        # --- Content Utama (Filter + Menu) ---
        ContentFrame = tk.Frame(self) 
        ContentFrame.pack(side=TOP, fill=BOTH, expand=True) 
        
        ContentFrame.grid_columnconfigure(0, weight=0) 
        ContentFrame.grid_columnconfigure(1, weight=1) 
        ContentFrame.grid_rowconfigure(0, weight=1) 
        
        # A. Frame Filter (Sidebar Kiri)
        self.FrameFilter = tk.Frame(ContentFrame, width=200, bg="#e0e0e0") 
        self.FrameFilter.grid(row=0, column=0, sticky="ns")
        self.FrameFilter.pack_propagate(False) 
        self.create_filter_sidebar()

        # Tombol Keranjang (Pojok kiri bawah FrameFilter)
        tk.Button(self.FrameFilter, 
               text="LIHAT KERANJANG", 
               command=lambda: controller.show_frame("HalamanOrder"), 
               bg="#FFA500", fg="white", font=("Arial", 14, "bold"),
               pady=10
               ).pack(side=BOTTOM, pady=10, padx=10, fill=X)
        
        # B. Frame untuk Menu (Area Kanan)
        self.FrameMenuWrapper = tk.Frame(ContentFrame) 
        self.FrameMenuWrapper.grid(row=0, column=1, sticky="nsew")
        
        self.FrameMenu = tk.Frame(self.FrameMenuWrapper) 
        self.FrameMenu.pack(expand=True, fill=BOTH)

        self.FrameMenuWrapper.bind("<Configure>", self.LayoutMenu) 
        self.LayoutMenu(None) 

    def update_pelanggan(self):
        nama = self.EntryNama.get().strip()
        meja = self.EntryMeja.get().strip()

        if not nama or not meja:
            messagebox.showwarning("Input Kurang", "Harap masukkan Nama dan Nomor Meja.")
            return

        self.controller.nama_pelanggan = nama
        self.controller.no_meja = meja
        self.LabelStatusMeja.config(text=f"Pesanan saat ini untuk: {nama} @ Meja {meja}")
        messagebox.showinfo("Update Sukses", f"Data pelanggan berhasil disimpan: {nama} di Meja {meja}.")
        
    def create_filter_sidebar(self):
        tk.Label(self.FrameFilter, text="KATEGORI", font=("Arial", 16, "bold"), bg="#e0e0e0").pack(pady=15, padx=10)
        
        for category in IMGKATEGORI:
            btn = tk.Button(
                self.FrameFilter,
                text=category,
                command=lambda cat=category: self.update_filter_selection(cat),
                font=("Arial", 14, "bold"),
                fg="black",
                relief=RAISED,
                width=15,
                pady=5
            )
            btn.pack(pady=5, padx=10, fill=X)
            self.filter_buttons[category] = btn

        self.update_filter_style()

    def update_filter_selection(self, new_category):
        self.filter_category.set(new_category)
        self.update_filter_style()
        self.apply_filter()

    def update_filter_style(self):
        active_cat = self.filter_category.get()
        for cat, btn in self.filter_buttons.items():
            if cat == active_cat:
                btn.config(bg="#4CAF50", fg="white", relief=SUNKEN)
            else:
                btn.config(bg="white", fg="black", relief=RAISED)

    def apply_filter(self):
        try:
            kolom_saat_ini = self.current_cols
        except AttributeError:
            kolom_saat_ini = 4
            
        self.buat_menu(kolom_saat_ini) 
 
    def hapus_konten(self): 
        for widget in self.FrameMenu.winfo_children(): 
            widget.destroy() 
        self.ImgRefren.clear() 
 
    def LayoutMenu(self, event): 
        try: 
            current_cols = self.current_cols 
        except AttributeError: 
            current_cols = 0 
        
        Screen = 880 if event is None else event.width 
 
        if Screen >= 1200: 
            LayImg = 5 
        elif Screen >= 900: 
            LayImg = 4 
        elif Screen >= 600: 
            LayImg = 3 
        elif Screen >= 300: 
            LayImg = 2 
        else: 
            LayImg = 1
             
        if LayImg != current_cols: 
            self.current_cols = LayImg 
            self.buat_menu(LayImg) 
 
    def handle_order_click(self, item_data): 
        if self.controller.nama_pelanggan == "Anonim" and self.controller.no_meja == "TakeAway":
            messagebox.showwarning("Informasi Pelanggan", "Harap masukkan Nama dan Nomor Meja, lalu tekan 'Pesan/Update Meja' sebelum memesan.")
            return

        AddToCart(self.controller.cart, item_data) 
        self.controller.show_frame("HalamanOrder") 
 
    def buat_menu(self, LayImg): 
        self.hapus_konten() 
        
        current_filter = self.filter_category.get()
        
        filtered_menu = []
        for item in InfoMenu: # Menggunakan InfoMenu Global
            item_category = item.get("kategori", "Lainnya")
            if current_filter == "Semua" or item_category == current_filter:
                filtered_menu.append(item)

        for i in range(LayImg): 
            self.FrameMenu.grid_columnconfigure(i, weight=1) 
        for i in range(LayImg, 5): 
            self.FrameMenu.grid_columnconfigure(i, weight=0) 
 
        for i, item in enumerate(filtered_menu): 
            row = i // LayImg 
            col = i % LayImg 
 
            ItemFrame = tk.Frame(self.FrameMenu, borderwidth=2, relief="groove") 
            ItemFrame.grid(row=row, column=col, padx=10, pady=10, sticky="NEW") 
            
            photo = LoadGambar(item["gambar"]) 
 
            if photo: 
                self.ImgRefren.append(photo) 
                 
                tk.LabelMenu = tk.Label( 
                    ItemFrame, 
                    image=photo, 
                    text=f"{item['nama']}\n{format_rupiah(item['harga'])}", 
                    compound=TOP, 
                    font=("Arial", 12, "bold"), 
                    relief="flat" 
                ) 
                tk.LabelMenu.pack(padx=5, pady=5) 
 
                tk.ButtonPesan = tk.Button( 
                    ItemFrame, 
                    text="ORDER", 
                    command=lambda menu_item=item: self.handle_order_click(menu_item), 
                    bg="#329CFF", fg="white", font=("Arial", 12) 
                ) 
                tk.ButtonPesan.pack(fill=X, padx=5, pady=5) 
            else: 
                tk.Label(ItemFrame, text=f"{item['nama']}\n{format_rupiah(item['harga'])}\n(Gambar tidak tersedia)", font=("Arial", 12)).pack(padx=5, pady=5) 

# =================================================================
# CLASS HALAMAN KERANJANG (ORDER)
# =================================================================
 
class HalamanOrder(tk.Frame): 
    # ... (Halaman Order sama seperti sebelumnya) ...
    def __init__(self, parent, controller): 
        tk.Frame.__init__(self, parent) 
        self.controller = controller 
         
        tk.Label(self, text="Keranjang Pesanan", font=("Arial", 28, "bold")).pack(pady=20) 
         
        FrameWrapper = tk.Frame(self)
        FrameWrapper.pack(fill=BOTH, expand=True, padx=50)
        FrameWrapper.grid_columnconfigure(0, weight=1)
        FrameWrapper.grid_rowconfigure(0, weight=1)

        self.FrameListPesanan = tk.Frame(FrameWrapper, relief="solid", borderwidth=1, padx=10, pady=10) 
        self.FrameListPesanan.grid(row=0, column=0, sticky="N") 
        
        self.FrameTotal = tk.Frame(self) 
        self.FrameTotal.pack(fill=X, padx=50, pady=10) 
        self.LabelTotalItem = tk.Label(self.FrameTotal, text="Total Jenis Item: 0", font=("Arial", 16, "bold")) 
        self.LabelTotalItem.pack(side=LEFT) 
        self.LabelTotalHarga = tk.Label(self.FrameTotal, text="Total Harga: Rp 0", font=("Arial", 16, "bold")) 
        self.LabelTotalHarga.pack(side=RIGHT) 
         
        tk.Button(self, 
               text="LANJUT KE PEMBAYARAN >>", 
               command=self.checkout, 
               bg="#28A745", fg="white", font=("Arial", 16, "bold") 
               ).pack(pady=10) 
         
        tk.Button(self, 
               text="Reset Keranjang", 
               command=self.reset_cart, 
               bg="#FF5733", fg="white", font=("Arial", 14) 
               ).pack(pady=5) 
         
        tk.Button(self, 
               text="<< KEMBALI KE MENU", 
               command=lambda: controller.show_frame("HalamanMenu"), 
               bg="#329CFF", fg="black", font=("Arial", 16, "bold") 
               ).pack(pady=10, ipadx=20, ipady=10) 
 
    def update_cart_display(self): 
        for widget in self.FrameListPesanan.winfo_children(): 
            widget.destroy() 
         
        cart = self.controller.cart 
        total_item_count = sum(item['jumlah'] for item in cart) 
        total_harga = sum(item['harga'] * item['jumlah'] for item in cart) 
         
        self.LabelTotalItem.config(text=f"Total Item: {total_item_count}") 
        self.LabelTotalHarga.config(text=f"Total Harga: {format_rupiah(total_harga)}") 
         
        if not cart: 
            tk.Label(self.FrameListPesanan, text="Keranjang kosong. Tambah pesanan dari menu!", font=("Arial", 14)).pack(pady=20, padx=20) 
        else: 
            FrameHeader = tk.Frame(self.FrameListPesanan, bg="#e0e0e0")
            FrameHeader.pack(fill=X, pady=5)
            tk.Label(FrameHeader, text="Item", font=("Arial", 12, "bold"), width=30).pack(side=LEFT, padx=10)
            tk.Label(FrameHeader, text="Jumlah", font=("Arial", 12, "bold"), width=10).pack(side=LEFT)
            tk.Label(FrameHeader, text="Subtotal", font=("Arial", 12, "bold"), width=15).pack(side=LEFT)
            
            for item in cart: 
                subtotal = item['harga'] * item['jumlah']
                ItemFrame = tk.Frame(self.FrameListPesanan, relief="groove", borderwidth=1) 
                ItemFrame.pack(fill=X, pady=5) 
                
                tk.Label(ItemFrame, text=item['nama'], font=("Arial", 12), width=30, anchor="w").pack(side=LEFT, padx=10) 
                
                tk.Button(ItemFrame, text="-", command=lambda i=item: self.change_quantity(i, -1), bg="#FFC107", font=("Arial", 12)).pack(side=RIGHT, padx=5) 
                tk.Label(ItemFrame, text=str(item['jumlah']), font=("Arial", 12), width=5).pack(side=RIGHT)
                tk.Button(ItemFrame, text="+", command=lambda i=item: self.change_quantity(i, 1), bg="#28A745", font=("Arial", 12)).pack(side=RIGHT, padx=5) 
                
                tk.Label(ItemFrame, text=format_rupiah(subtotal), font=("Arial", 12), width=15, anchor="e").pack(side=RIGHT, padx=10)
 
    def change_quantity(self, item, delta): 
        item['jumlah'] += delta 
        if item['jumlah'] <= 0: 
            self.controller.cart.remove(item) 
        self.update_cart_display() 
 
    def reset_cart(self): 
        self.controller.cart.clear() 
        self.update_cart_display() 
        messagebox.showinfo("Keranjang", "Keranjang berhasil dikosongkan.")
 
    def checkout(self): 
        if not self.controller.cart: 
            messagebox.showwarning("Checkout", "Keranjang kosong, tidak bisa checkout.")
            return 
        
        # Cek data pelanggan
        if self.controller.nama_pelanggan == "Anonim" and self.controller.no_meja == "TakeAway":
            messagebox.showwarning("Informasi Pelanggan", "Harap lengkapi Nama dan Nomor Meja di halaman Menu.")
            self.controller.show_frame("HalamanMenu")
            return
            
        self.controller.show_frame("HalamanPembayaran") 
 
# =================================================================
# CLASS HALAMAN PEMBAYARAN
# =================================================================
 
class HalamanPembayaran(tk.Frame): 
    # ... (Halaman Pembayaran sama seperti sebelumnya) ...
    def __init__(self, parent, controller): 
        tk.Frame.__init__(self, parent) 
        self.controller = controller 
        self.qr_image = None 
        self.payment_method = tk.StringVar(value="QRIS") 
        self.total_harga = 0
        self.nama_pelanggan = "" 
        self.no_meja = ""        
 
        tk.Label(self, text="Pembayaran", font=("Arial", 28, "bold")).pack(pady=20) 
        
        self.LabelDetailPesanan = tk.Label(self, text="", font=("Arial", 14, "italic"))
        self.LabelDetailPesanan.pack(pady=5)
         
        self.LabelTotal = tk.Label(self, text="Total Pembayaran: Rp 0", font=("Arial", 18, "bold")) 
        self.LabelTotal.pack(pady=10) 
 
        FrameRadio = tk.Frame(self)
        FrameRadio.pack(pady=10)
        
        tk.Radiobutton(FrameRadio, text="QRIS", variable=self.payment_method, value="QRIS", font=("Arial", 14), command=self.update_qr).pack(side=LEFT, padx=10) 
        tk.Radiobutton(FrameRadio, text="Cash", variable=self.payment_method, value="Cash", font=("Arial", 14), command=self.update_qr).pack(side=LEFT, padx=10) # Mengganti OVO/GoPay jadi Cash
         
        self.LabelQR = tk.Label(self) 
        self.LabelQR.pack(pady=20) 
         
        tk.Label(self, text="Pilih metode pembayaran (QRIS/Cash)", font=("Arial", 14)).pack(pady=10) 
         
        tk.Button(self, 
               text="Pembayaran Selesai (Catat Transaksi)", 
               command=self.payment_done, 
               bg="#28A745", fg="white", font=("Arial", 16, "bold") 
               ).pack(pady=20) 
         
        tk.Button(self, 
               text="<< Back to Keranjang", 
               command=lambda: controller.show_frame("HalamanOrder"), 
               bg="#329CFF", fg="black", font=("Arial", 16, "bold") 
               ).pack(pady=10, ipadx=20, ipady=10) 
 
    def set_payment_data(self, total_harga, nama_pelanggan, no_meja): 
        self.total_harga = total_harga
        self.nama_pelanggan = nama_pelanggan
        self.no_meja = no_meja

        self.LabelDetailPesanan.config(text=f"Pesanan untuk: {nama_pelanggan} (Meja {no_meja})")
        self.LabelTotal.config(text=f"Total Pembayaran: {format_rupiah(total_harga)}") 
        self.update_qr()
 
    def update_qr(self):
        method = self.payment_method.get()
        if method == "QRIS":
            qr_data = f"PAY: CafeIKO | QRIS | {format_rupiah(self.total_harga)}"
            self.qr_image = GenerateQR(qr_data) 
            self.LabelQR.config(image=self.qr_image) 
        else: # Cash
            self.LabelQR.config(image="")
            self.LabelQR.config(text="Pembayaran Tunai Diterima Kasir", font=("Arial", 16, "bold"))
 
    def payment_done(self): 
        total_harga = self.total_harga
        
        # 1. Catat ke Active Orders (untuk Kasir/Waiter)
        order_data = self.controller.create_new_order(total_harga)

        # 2. Catat ke Sales Log
        order_data['payment_method'] = self.payment_method.get()
        success = LogSales(order_data)
        
        if success:
            # Hapus dari active_orders (Kasir/Waiter akan menandai paid/served)
            # Kita biarkan Kasir yang menandai sudah dibayar.

            messagebox.showinfo("Pembayaran Berhasil", f"Order {order_data['id']} ({self.nama_pelanggan}) berhasil dicatat. Silakan tunggu konfirmasi Kasir.")
        else:
            messagebox.showerror("Error", "Gagal mencatat data penjualan.")

        # Reset sesi pelanggan
        self.controller.cart.clear() 
        self.controller.nama_pelanggan = "Anonim"
        self.controller.no_meja = "TakeAway"
        
        self.controller.show_frame("HalamanMenu") 

# =================================================================
# DASHBOARD ADMIN (CRUD MENU)
# =================================================================

class HalamanAdminMenu(tk.Frame):
    def __init__(self, parent, controller):
        tk.Frame.__init__(self, parent)
        self.controller = controller
        
        tk.Label(self, text="Admin Dashboard: Kelola Menu", font=("Arial", 28, "bold")).pack(pady=20)
        
        tk.Button(self, text="Logout", command=controller.logout, bg="#FF5733", fg="white").pack(anchor=NE, padx=20, pady=5)
        
        FrameKontrol = tk.Frame(self)
        FrameKontrol.pack(fill=X, padx=50)

        tk.Button(FrameKontrol, text="Tambah Menu Baru", command=self.add_menu, bg="#28A745", fg="white", font=("Arial", 14)).pack(side=LEFT, padx=10)
        
        self.FrameList = tk.Frame(self)
        self.FrameList.pack(fill=BOTH, expand=True, padx=50, pady=20)
        
        self.update_menu_display()

    def update_menu_display(self):
        for widget in self.FrameList.winfo_children():
            widget.destroy()
            
        tk.Label(self.FrameList, text="ID", font=("Arial", 12, "bold"), width=5, relief=RIDGE).grid(row=0, column=0, sticky="ew")
        tk.Label(self.FrameList, text="Nama", font=("Arial", 12, "bold"), width=30, relief=RIDGE).grid(row=0, column=1, sticky="ew")
        tk.Label(self.FrameList, text="Harga", font=("Arial", 12, "bold"), width=15, relief=RIDGE).grid(row=0, column=2, sticky="ew")
        tk.Label(self.FrameList, text="Kategori", font=("Arial", 12, "bold"), width=15, relief=RIDGE).grid(row=0, column=3, sticky="ew")
        tk.Label(self.FrameList, text="Aksi", font=("Arial", 12, "bold"), width=30, relief=RIDGE).grid(row=0, column=4, sticky="ew", columnspan=3)
        
        for i, item in enumerate(InfoMenu):
            row = i + 1
            tk.Label(self.FrameList, text=item['id']).grid(row=row, column=0, sticky="ew")
            tk.Label(self.FrameList, text=item['nama']).grid(row=row, column=1, sticky="ew")
            tk.Label(self.FrameList, text=format_rupiah(item['harga'])).grid(row=row, column=2, sticky="ew")
            tk.Label(self.FrameList, text=item['kategori']).grid(row=row, column=3, sticky="ew")
            
            # Tombol Edit
            tk.Button(self.FrameList, text="Edit", command=lambda x=item: self.edit_menu(x), bg="#FFC107").grid(row=row, column=4, sticky="ew", padx=2, pady=2)
            # Tombol Ganti Gambar (Simulasi)
            tk.Button(self.FrameList, text="Ganti Gbr", command=lambda x=item: messagebox.showinfo("Simulasi", f"Ganti gambar untuk {x['nama']}"), bg="#329CFF").grid(row=row, column=5, sticky="ew", padx=2, pady=2)
            # Tombol Hapus
            tk.Button(self.FrameList, text="Hapus", command=lambda x=item: self.delete_menu(x), bg="#FF5733", fg="white").grid(row=row, column=6, sticky="ew", padx=2, pady=2)

    def add_menu(self):
        global NEXT_MENU_ID
        dialog = simpledialog.askstring("Tambah Menu", "Masukkan Nama Menu Baru:")
        if dialog:
            nama = dialog
            harga = simpledialog.askinteger("Tambah Menu", f"Masukkan Harga {nama}:", initialvalue=10000)
            kategori = simpledialog.askstring("Tambah Menu", f"Masukkan Kategori {nama} (Minuman/Dessert):", initialvalue="Minuman")
            
            if nama and harga and kategori:
                new_item = {
                    "id": NEXT_MENU_ID,
                    "nama": nama,
                    "gambar": "img/default.jpg", # Placeholder
                    "harga": harga,
                    "kategori": kategori.capitalize()
                }
                InfoMenu.append(new_item)
                NEXT_MENU_ID += 1
                messagebox.showinfo("Sukses", f"Menu {nama} berhasil ditambahkan.")
                self.update_menu_display()

    def edit_menu(self, item):
        new_nama = simpledialog.askstring("Edit Nama", f"Ganti nama {item['nama']} menjadi:", initialvalue=item['nama'])
        new_harga = simpledialog.askinteger("Edit Harga", f"Ganti harga {item['nama']} menjadi:", initialvalue=item['harga'])
        new_kategori = simpledialog.askstring("Edit Kategori", f"Ganti kategori {item['nama']} menjadi (Minuman/Dessert):", initialvalue=item['kategori'])

        if new_nama and new_harga and new_kategori:
            item['nama'] = new_nama
            item['harga'] = new_harga
            item['kategori'] = new_kategori.capitalize()
            messagebox.showinfo("Sukses", f"Menu {new_nama} berhasil diperbarui.")
            self.update_menu_display()

    def delete_menu(self, item):
        if messagebox.askyesno("Konfirmasi Hapus", f"Yakin ingin menghapus {item['nama']}?"):
            InfoMenu.remove(item)
            messagebox.showinfo("Sukses", f"{item['nama']} berhasil dihapus.")
            self.update_menu_display()


# =================================================================
# DASHBOARD KASIR
# =================================================================

class HalamanKasir(tk.Frame):
    def __init__(self, parent, controller):
        tk.Frame.__init__(self, parent)
        self.controller = controller
        
        tk.Label(self, text="Kasir Dashboard: Cek Pembayaran", font=("Arial", 28, "bold")).pack(pady=20)
        tk.Button(self, text="Logout", command=controller.logout, bg="#FF5733", fg="white").pack(anchor=NE, padx=20, pady=5)
        
        self.FrameList = tk.Frame(self)
        self.FrameList.pack(fill=BOTH, expand=True, padx=50, pady=20)
        
        self.update_payment_list()

    def update_payment_list(self):
        for widget in self.FrameList.winfo_children():
            widget.destroy()
            
        orders = self.controller.active_orders
        
        if not orders:
            tk.Label(self.FrameList, text="Tidak ada pesanan menunggu pembayaran.", font=("Arial", 14)).pack(pady=50)
            return

        # Header Tabel
        cols = ["ID", "Meja", "Pelanggan", "Total", "Detail Pembelian", "Status", "Aksi"]
        for j, col in enumerate(cols):
            tk.Label(self.FrameList, text=col, font=("Arial", 12, "bold"), relief=RIDGE).grid(row=0, column=j, sticky="ew")
        
        for i, order in enumerate(orders):
            row = i + 1
            
            # Detail Pembelian
            detail = ", ".join([f"{item['nama']} ({item['jumlah']}x)" for item in order['cart']])
            
            tk.Label(self.FrameList, text=order['id']).grid(row=row, column=0, sticky="ew")
            tk.Label(self.FrameList, text=order['no_meja']).grid(row=row, column=1, sticky="ew")
            tk.Label(self.FrameList, text=order['nama_pelanggan']).grid(row=row, column=2, sticky="ew")
            tk.Label(self.FrameList, text=format_rupiah(order['total_harga']), fg="red").grid(row=row, column=3, sticky="ew")
            tk.Label(self.FrameList, text=detail).grid(row=row, column=4, sticky="ew")
            tk.Label(self.FrameList, text=order['status'], fg="blue").grid(row=row, column=5, sticky="ew")

            # Tombol Aksi: Tandai Sudah Dibayar
            tk.Button(self.FrameList, text="Tandai PAID", command=lambda x=order: self.mark_paid(x), bg="#28A745", fg="white").grid(row=row, column=6, sticky="ew", padx=2, pady=2)

    def mark_paid(self, order):
        if messagebox.askyesno("Konfirmasi Pembayaran", f"Pembayaran untuk Order {order['id']} ({order['nama_pelanggan']}) sebesar {format_rupiah(order['total_harga'])} sudah diterima?"):
            
            # Hapus dari daftar aktif karena sudah dibayar
            self.controller.active_orders.remove(order)
            
            # Beri tahu Waiter untuk memperbarui daftarnya
            if "HalamanWaiter" in self.controller.frames:
                self.controller.frames["HalamanWaiter"].update_orders_display()
                
            messagebox.showinfo("Sukses", f"Order {order['id']} ditandai LUNAS dan dihapus dari antrian kasir.")
            self.update_payment_list()


# =================================================================
# DASHBOARD WAITER
# =================================================================

class HalamanWaiter(tk.Frame):
    def __init__(self, parent, controller):
        tk.Frame.__init__(self, parent)
        self.controller = controller
        
        tk.Label(self, text="Waiter Dashboard: Daftar Pesanan Meja", font=("Arial", 28, "bold")).pack(pady=20)
        tk.Button(self, text="Logout", command=controller.logout, bg="#FF5733", fg="white").pack(anchor=NE, padx=20, pady=5)
        
        self.FrameList = tk.Frame(self)
        self.FrameList.pack(fill=BOTH, expand=True, padx=50, pady=20)
        
        self.update_orders_display()

    def update_orders_display(self):
        for widget in self.FrameList.winfo_children():
            widget.destroy()
            
        orders = self.controller.active_orders
        
        if not orders:
            tk.Label(self.FrameList, text="Tidak ada pesanan yang menunggu dilayani.", font=("Arial", 14)).pack(pady=50)
            return

        # Header Tabel
        cols = ["ID", "Meja", "Pelanggan", "Pesanan", "Status", "Aksi"]
        for j, col in enumerate(cols):
            tk.Label(self.FrameList, text=col, font=("Arial", 12, "bold"), relief=RIDGE).grid(row=0, column=j, sticky="ew")
        
        for i, order in enumerate(orders):
            row = i + 1
            
            # Detail Pesanan
            detail = ", ".join([f"{item['nama']} ({item['jumlah']}x)" for item in order['cart']])
            
            tk.Label(self.FrameList, text=order['id']).grid(row=row, column=0, sticky="ew")
            tk.Label(self.FrameList, text=order['no_meja']).grid(row=row, column=1, sticky="ew")
            tk.Label(self.FrameList, text=order['nama_pelanggan']).grid(row=row, column=2, sticky="ew")
            tk.Label(self.FrameList, text=detail).grid(row=row, column=3, sticky="ew")
            tk.Label(self.FrameList, text="Menunggu Pembayaran", fg="orange").grid(row=row, column=4, sticky="ew")

            # Tombol Aksi: Tandai Sudah Dilayani
            tk.Button(self.FrameList, text="Dilayani/Bersih", command=lambda x=order: self.mark_served(x), bg="#329CFF", fg="white").grid(row=row, column=5, sticky="ew", padx=2, pady=2)

    def mark_served(self, order):
        if messagebox.askyesno("Konfirmasi Layanan", f"Yakin Meja {order['no_meja']} sudah dilayani dan meja sudah bersih? (Pesanan akan dihapus dari daftar)"):
            
            # Hapus pesanan dari daftar aktif. (Asumsi: Kasir sudah menandai PAID, dan Waiter membersihkan meja)
            if order in self.controller.active_orders:
                self.controller.active_orders.remove(order)
            
            messagebox.showinfo("Sukses", f"Pesanan Meja {order['no_meja']} selesai dilayani dan dihapus dari antrian.")
            self.update_orders_display()


# =================================================================
# DASHBOARD BOSS
# =================================================================

class HalamanBoss(tk.Frame):
    def __init__(self, parent, controller):
        tk.Frame.__init__(self, parent)
        self.controller = controller
        
        tk.Label(self, text="Boss Dashboard: Laporan & Analisis", font=("Arial", 28, "bold")).pack(pady=20)
        tk.Button(self, text="Logout", command=controller.logout, bg="#FF5733", fg="white").pack(anchor=NE, padx=20, pady=5)
        
        self.FrameLaporan = tk.Frame(self)
        self.FrameLaporan.pack(fill=BOTH, expand=True, padx=50, pady=20)
        
        self.generate_reports()

    def generate_reports(self):
        for widget in self.FrameLaporan.winfo_children():
            widget.destroy()
            
        try:
            df = pd.read_csv('sales_data.csv')
            df['timestamp'] = pd.to_datetime(df['timestamp'])
        except FileNotFoundError:
            tk.Label(self.FrameLaporan, text="File 'sales_data.csv' tidak ditemukan. Tidak dapat membuat laporan.", font=("Arial", 14, "bold")).pack(pady=50)
            return
        except ImportError:
            tk.Label(self.FrameLaporan, text="Library pandas tidak terinstall. Laporan Boss diabaikan.", font=("Arial", 14, "bold")).pack(pady=50)
            return

        # --- Laporan Penjualan (Mingguan/Bulanan/Tahunan) ---
        tk.Label(self.FrameLaporan, text="LAPORAN PENJUALAN TOTAL", font=("Arial", 16, "bold"), fg="#007BFF").pack(pady=10)
        
        now = pd.Timestamp('now')
        
        # Penjualan Mingguan
        mingguan = df[df['timestamp'] >= (now - pd.Timedelta(weeks=1))]['total_harga'].sum()
        tk.Label(self.FrameLaporan, text=f"Penjualan Mingguan: {format_rupiah(mingguan)}", font=("Arial", 14)).pack(anchor=W, padx=20)

        # Penjualan Bulanan
        bulanan = df[df['timestamp'] >= (now - pd.Timedelta(days=30))]['total_harga'].sum()
        tk.Label(self.FrameLaporan, text=f"Penjualan Bulanan: {format_rupiah(bulanan)}", font=("Arial", 14)).pack(anchor=W, padx=20)
        
        # Penjualan Tahunan
        tahunan = df[df['timestamp'] >= (now - pd.Timedelta(days=365))]['total_harga'].sum()
        tk.Label(self.FrameLaporan, text=f"Penjualan Tahunan: {format_rupiah(tahunan)}", font=("Arial", 14)).pack(anchor=W, padx=20)
        
        # --- List Menu Terlaris ---
        tk.Label(self.FrameLaporan, text="MENU PALING BANYAK DIBELI", font=("Arial", 16, "bold"), fg="#4CAF50").pack(pady=20)
        
        item_counts = {}
        for index, row in df.iterrows():
            details = row['item_details'].split('; ')
            for item in details:
                if '(' in item and ')' in item:
                    name = item.split(' (')[0].strip()
                    try:
                        count = int(item.split('(')[1].strip().replace('x)', ''))
                        item_counts[name] = item_counts.get(name, 0) + count
                    except:
                        continue
        
        if item_counts:
            sorted_items = sorted(item_counts.items(), key=lambda x: x[1], reverse=True)
            
            FrameTerlaris = tk.Frame(self.FrameLaporan)
            FrameTerlaris.pack(pady=10)
            
            tk.Label(FrameTerlaris, text="Nama Menu", font=("Arial", 12, "bold"), width=30, relief=RIDGE).grid(row=0, column=0)
            tk.Label(FrameTerlaris, text="Jumlah Terjual", font=("Arial", 12, "bold"), width=15, relief=RIDGE).grid(row=0, column=1)

            for i, (name, count) in enumerate(sorted_items[:10]): # Tampilkan 10 teratas
                tk.Label(FrameTerlaris, text=name).grid(row=i+1, column=0, sticky="ew")
                tk.Label(FrameTerlaris, text=count).grid(row=i+1, column=1, sticky="ew")
        else:
            tk.Label(self.FrameLaporan, text="Belum ada data penjualan item yang tercatat.", font=("Arial", 12)).pack()


# =================================================================
# EKSEKUSI APLIKASI
# =================================================================
 
if __name__ == "__main__": 
    # Pastikan pandas tersedia untuk Boss Report
    try:
        import pandas as pd
    except ImportError:
        messagebox.showerror("Dependency Error", "Library 'pandas' tidak ditemukan. Boss Report tidak akan berfungsi.")

    # Inisialisasi Aplikasi
    app = Aplikasi() 
    app.mainloop()