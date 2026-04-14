import tkinter as tk
from tkinter import ttk, messagebox
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *
from ultralytics import YOLO
import cv2
from PIL import Image, ImageTk
from datetime import datetime
import os

# ========================== CẤU HÌNH ==========================
model = YOLO("box.pt")   

price_dict = {
    "Blue Box": 5000,
    "Yellow Box": 10000,
    "Red Box": 15000,
}

# ========================== GUI ==========================
root = ttkb.Window(themename="darkly")
root.title("Smart Checkout - Hệ thống thanh toán tự động")
root.geometry("1250x720")
root.minsize(1150, 680)

cap = cv2.VideoCapture(0)
count_dict = {key: 0 for key in price_dict.keys()}
current_total = 0

# ==================== LAYOUT ====================
main_pane = ttkb.Panedwindow(root, orient=tk.HORIZONTAL)
main_pane.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

left_frame = ttkb.Frame(main_pane)
main_pane.add(left_frame, weight=100)

ttkb.Label(left_frame, text="📹 Camera Nhận Diện", 
           font=("Helvetica", 18, "bold")).pack(pady=12)

camera_label = ttkb.Label(left_frame, relief="flat", bootstyle="dark")
camera_label.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

right_frame = ttkb.Frame(main_pane)
main_pane.add(right_frame, weight=2)

ttkb.Label(right_frame, text="🛒 Thông Tin Thanh Toán", 
           font=("Helvetica", 18, "bold")).pack(pady=(0, 15))

detect_frame = ttkb.Labelframe(right_frame, text=" Vật phẩm phát hiện ", bootstyle="primary")
detect_frame.pack(fill=tk.X, padx=12, pady=8)

object_labels = {}
for obj in price_dict.keys():
    lbl = ttkb.Label(detect_frame, text=f"{obj}: 0 cái", 
                     font=("Helvetica", 13))
    lbl.pack(anchor="w", padx=20, pady=6)
    object_labels[obj] = lbl

receipt_frame = ttkb.Labelframe(right_frame, text=" 📋 Hóa đơn tạm tính ", bootstyle="info")
receipt_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=10)

receipt_text = tk.Text(receipt_frame, height=14, font=("Consolas", 11), 
                       bg="#1e1e1e", fg="#ffffff", state="disabled", wrap="none")
receipt_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

total_var = tk.StringVar(value="Tổng tiền: 0 VND")
total_label = ttkb.Label(right_frame, textvariable=total_var, 
                         font=("Helvetica", 18, "bold"), bootstyle="success")
total_label.pack(pady=12)

btn_frame = ttkb.Frame(right_frame)
btn_frame.pack(pady=10)

ttkb.Button(btn_frame, text="💰 Thanh Toán", bootstyle="success", width=16,
            command=lambda: process_payment()).grid(row=0, column=0, padx=6)

ttkb.Button(btn_frame, text="🔄 Reset", bootstyle="warning", width=12,
            command=lambda: reset_all()).grid(row=0, column=1, padx=6)

ttkb.Button(btn_frame, text="✕ Thoát", bootstyle="danger", width=10,
            command=root.quit).grid(row=0, column=2, pady=12)

# ========================== CÁC HÀM CẬP NHẬT ==========================
def update_receipt():
    global current_total
    receipt_text.config(state="normal")
    receipt_text.delete(1.0, tk.END)

    receipt_text.insert(tk.END, "=== HÓA ĐƠN TẠM TÍNH ===\n")
    receipt_text.insert(tk.END, f"Thời gian: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
    receipt_text.insert(tk.END, "-" * 45 + "\n\n")

    for item, qty in count_dict.items():
        if qty > 0:
            subtotal = qty * price_dict[item]
            receipt_text.insert(tk.END, 
                f"{item:<15} x {qty:2d}   = {subtotal:8,} VND\n")

    receipt_text.insert(tk.END, "-" * 45 + "\n")
    receipt_text.insert(tk.END, f"TỔNG CỘNG: {current_total:,} VND\n")
    receipt_text.config(state="disabled")

def update_frame():
    global count_dict, current_total

    ret, frame = cap.read()
    if not ret:
        root.after(16, update_frame)
        return

    results = model(frame, conf=0.5, verbose=False)
    annotated_frame = results[0].plot()

    count_dict = {key: 0 for key in price_dict.keys()}

    for box in results[0].boxes:
        cls_id = int(box.cls[0])
        label = model.names[cls_id]
        if label in count_dict:
            count_dict[label] += 1

    for obj, lbl in object_labels.items():
        lbl.config(text=f"{obj}: {count_dict[obj]} cái")

    current_total = sum(count_dict[item] * price_dict[item] for item in count_dict)
    total_var.set(f"Tổng tiền: {current_total:,} VND")

    update_receipt()

    img_rgb = cv2.cvtColor(annotated_frame, cv2.COLOR_BGR2RGB)
    img_pil = Image.fromarray(img_rgb)
    img_tk = ImageTk.PhotoImage(img_pil.resize((800, 600)))

    camera_label.imgtk = img_tk
    camera_label.configure(image=img_tk)

    root.after(20, update_frame)

# ========================== THANH TOÁN + TỰ ĐỘNG LƯU HÓA ĐƠN ==========================
def process_payment():
    global current_total
    if current_total == 0:
        messagebox.showwarning("Cảnh báo", "Chưa có vật phẩm nào được phát hiện!")
        return

    qr_path = r"G:\pen_and_eraser\Thi_giac_may_tinh\qr.jpg"

    if not os.path.exists(qr_path):
        messagebox.showerror("❌ Không tìm thấy QR", 
            f"Không tìm thấy file QR tại:\n\n{qr_path}")
        return

    order_id = datetime.now().strftime("%Y%m%d%H%M%S")

    pay_win = ttkb.Toplevel(root)
    pay_win.title("Xác nhận thanh toán")
    pay_win.geometry("560x720")
    pay_win.resizable(False, False)
    pay_win.grab_set()

    ttkb.Label(pay_win, text="🛒 XÁC NHẬN THANH TOÁN", 
               font=("Helvetica", 16, "bold"), bootstyle="primary").pack(pady=12)

    # Chi tiết đơn hàng
    details_frame = ttkb.Labelframe(pay_win, text=" Chi tiết đơn hàng ", bootstyle="info")
    details_frame.pack(fill=tk.X, padx=25, pady=8)

    details_text = tk.Text(details_frame, height=9, font=("Consolas", 11),
                           bg="#1e1e1e", fg="#ffffff", wrap="word")
    details_text.pack(padx=15, pady=10, fill=tk.BOTH, expand=True)

    details_text.insert(tk.END, f"Thời gian : {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
    details_text.insert(tk.END, f"Mã đơn    : {order_id}\n\n")
    details_text.insert(tk.END, "SẢN PHẨM:\n" + "-"*52 + "\n")

    for item, qty in count_dict.items():
        if qty > 0:
            subtotal = qty * price_dict[item]
            details_text.insert(tk.END, 
                f"{item:<20} x {qty:2d}   = {subtotal:10,} VND\n")

    details_text.insert(tk.END, "-"*52 + "\n")
    details_text.insert(tk.END, f"TỔNG CỘNG : {current_total:,} VND\n")
    details_text.config(state="disabled")

    # QR Code
    ttkb.Label(pay_win, text="📱 Quét mã QR để thanh toán", 
               font=("Helvetica", 12, "bold")).pack(pady=(15, 5))

    try:
        qr_pil = Image.open(qr_path)
        qr_pil = qr_pil.resize((280, 280), Image.LANCZOS)
        qr_photo = ImageTk.PhotoImage(qr_pil)
        
        qr_label = ttkb.Label(pay_win, image=qr_photo, relief="solid", bootstyle="light")
        qr_label.image = qr_photo
        qr_label.pack(pady=8)
    except Exception as e:
        messagebox.showerror("Lỗi", f"Không mở được ảnh QR:\n{str(e)}")
        pay_win.destroy()
        return

    ttkb.Label(pay_win, text="Sau khi quét và thanh toán xong, vui lòng xác nhận bên dưới", 
               font=("Helvetica", 10)).pack(pady=(5, 15))

    # Nút
    btn_frame = ttkb.Frame(pay_win)
    btn_frame.pack(pady=10)

    def confirm_payment():
        # Tự động lưu hóa đơn
        save_folder = r"G:\pen_and_eraser\Thi_giac_may_tinh\Data"
        os.makedirs(save_folder, exist_ok=True)

        filename = os.path.join(save_folder, f"hoadon_{order_id}.txt")

        try:
            with open(filename, "w", encoding="utf-8") as f:
                f.write("=== HÓA ĐƠN THANH TOÁN ===\n")
                f.write(f"Thời gian: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
                f.write(f"Mã đơn hàng: {order_id}\n\n")
                
                for item, qty in count_dict.items():
                    if qty > 0:
                        subtotal = qty * price_dict[item]
                        f.write(f"{item:<20} x {qty:2d}   = {subtotal:10,} VND\n")
                
                f.write("\n" + "="*55 + "\n")
                f.write(f"TỔNG CỘNG: {current_total:,} VND\n")
                f.write("="*55 + "\n")

            messagebox.showinfo("✅ Thanh toán thành công", 
                               f"Đã thanh toán {current_total:,} VND\n"
                               f"Hóa đơn đã được lưu tại:\n{filename}")
            
        except Exception as e:
            messagebox.showerror("Lỗi lưu hóa đơn", str(e))

        pay_win.destroy()
        reset_all()

    ttkb.Button(btn_frame, text="✅ Xác nhận đã thanh toán", bootstyle="success", 
                width=24, command=confirm_payment).pack(side=tk.LEFT, padx=12)

    ttkb.Button(btn_frame, text="✕ Hủy", bootstyle="danger", 
                width=15, command=pay_win.destroy).pack(side=tk.LEFT, padx=12)

# ========================== RESET ==========================
def reset_all():
    global current_total
    current_total = 0
    total_var.set("Tổng tiền: 0 VND")
    
    for obj, lbl in object_labels.items():
        lbl.config(text=f"{obj}: 0 cái")
    
    update_receipt()

# ========================== CHẠY ỨNG DỤNG ==========================
update_frame()
root.protocol("WM_DELETE_WINDOW", lambda: (cap.release(), root.destroy()))
root.mainloop()

cap.release()
cv2.destroyAllWindows()