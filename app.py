from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3

app = Flask(__name__)
app.secret_key = 'kunci_rahasia_anda'

def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def landing_page():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role') 

        if not role:
            return render_template('login.html', error="Silakan pilih role!")

        session['role'] = role
        session['user_email'] = email

        if role == 'admin':
            return redirect(url_for('admin_dashboard'))
        elif role == 'host':
            return redirect(url_for('host_dashboard'))
        else:
            return redirect(url_for('driver_map')) 
            
    return render_template('login.html')

# --- PERBAIKAN DRIVER MAP (Menghapus KeyError 'slot_terisi') ---
@app.route('/driver/map')
def driver_map():
    conn = get_db_connection()
    lahan_db = conn.execute('SELECT * FROM lahan WHERE is_verified = 1').fetchall()
    
    lahan_untuk_driver = []
    waktu_sekarang = datetime.now().strftime("%H:%M")

    for lahan in lahan_db:
        item = dict(lahan)
        
        terisi = conn.execute('SELECT COUNT(*) FROM riwayat WHERE tempat = ? AND status = "masuk"', 
                              (item['nama_lahan'],)).fetchone()[0]
        
        # --- PERBAIKAN LOGIKA JAM OPERASIONAL ---
        buka = item.get('jam_buka', '00:00')
        tutup = item.get('jam_tutup', '23:59')

        if buka < tutup:
            # Operasional normal (misal 08:00 - 22:00)
            is_tutup = waktu_sekarang < buka or waktu_sekarang > tutup
        else:
            # Operasional lewat tengah malam (misal 23:00 - 01:00)
            # Lahan BUKA jika jam sekarang >= jam buka ATAU jam sekarang <= jam tutup
            is_tutup = not (waktu_sekarang >= buka or waktu_sekarang <= tutup)
        # ----------------------------------------

        is_penuh = terisi >= item.get('kapasitas', 10)

        if is_tutup:
            item['status_label'] = "Tutup"
            item['badge_color'] = "bg-danger"
            item['can_book'] = False
        elif is_penuh:
            item['status_label'] = "Penuh"
            item['badge_color'] = "bg-warning text-dark"
            item['can_book'] = False
        else:
            item['status_label'] = "Tersedia"
            item['badge_color'] = "bg-success"
            item['can_book'] = True
            
        item['sisa_slot'] = item.get('kapasitas', 10) - terisi
        lahan_untuk_driver.append(item)

    conn.close()
    return render_template('driver_map.html', lahan_parkir=lahan_untuk_driver)

@app.route('/booking/<int:id>')
def booking(id):
    conn = get_db_connection()
    lahan = conn.execute('SELECT * FROM lahan WHERE id = ?', (id,)).fetchone()
    
    if not lahan:
        conn.close()
        return "Lahan tidak ditemukan", 404

    terisi = conn.execute('SELECT COUNT(*) FROM riwayat WHERE tempat = ? AND status = "masuk"', 
                          (lahan['nama_lahan'],)).fetchone()[0]
    
    sisa_slot = lahan['kapasitas'] - terisi
    conn.close()
    
    return render_template('booking.html', lahan=lahan, sisa_slot=sisa_slot)

@app.route('/api/book', methods=['POST'])
def process_booking():
    tempat = request.form.get('tempat')
    biaya = request.form.get('biaya') 
    plat = request.form.get('plat')
    waktu_masuk = request.form.get('waktu_masuk')
    tanggal = datetime.now().strftime("%d %b %Y")

    conn = get_db_connection()
    cursor = conn.cursor() # Gunakan cursor untuk mengambil ID terakhir
    cursor.execute('''
        INSERT INTO riwayat (tempat, tanggal, biaya, plat, status) 
        VALUES (?, ?, ?, ?, ?)
    ''', (tempat, f"{tanggal}, {waktu_masuk}", biaya, plat, 'masuk'))
    
    # AMBIL ID BARU YANG BARU SAJA DIINSERT
    new_id = cursor.lastrowid
    
    conn.commit()
    conn.close()

    # PERBAIKAN: Masukkan id=new_id ke dalam url_for
    return redirect(url_for('view_ticket', id=new_id))

@app.route('/host/dashboard')
def host_dashboard():
    if session.get('role') != 'host':
        return redirect(url_for('login'))

    active_tab = request.args.get('tab', 'ringkasan')
    conn = get_db_connection()
    
    lahan_db = conn.execute('SELECT * FROM lahan').fetchall()
    riwayat_transaksi = conn.execute('SELECT * FROM riwayat ORDER BY id DESC').fetchall()
    
    total_pendapatan = 0
    for tr in riwayat_transaksi:
        harga_clean = tr['biaya'].replace('Rp', '').replace('.', '').replace(',', '').strip()
        try:
            total_pendapatan += int(harga_clean)
        except:
            continue

    lahan_terupdate = []
    waktu_sekarang = datetime.now().strftime("%H:%M")

    for lahan in lahan_db:
        item = dict(lahan)
        terisi = conn.execute('SELECT COUNT(*) FROM riwayat WHERE tempat = ? AND status = "masuk"', 
                              (item['nama_lahan'],)).fetchone()[0]
        
        tutup = waktu_sekarang < item.get('jam_buka', '00:00') or waktu_sekarang > item.get('jam_tutup', '23:59')
        penuh = terisi >= item.get('kapasitas', 10)

        if tutup:
            item['status_label'] = "Tutup"
            item['badge_color'] = "bg-danger"
        elif penuh:
            item['status_label'] = "Penuh"
            item['badge_color'] = "bg-warning text-dark"
        else:
            item['status_label'] = "Tersedia"
            item['badge_color'] = "bg-success"
            
        item['sisa_slot'] = item.get('kapasitas', 10) - terisi
        lahan_terupdate.append(item)

    conn.close()
    return render_template('dashboard.html', 
                           lahan_saya=lahan_terupdate, 
                           riwayat_transaksi=riwayat_transaksi, 
                           total_pendapatan=total_pendapatan, 
                           active_tab=active_tab)

@app.route('/admin/dashboard')
def admin_dashboard():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    
    # 1. VIEW TRANSACTION REPORTS & MONITOR USAGE
    laporan_transaksi = conn.execute('SELECT * FROM riwayat ORDER BY id DESC').fetchall()
    total_lahan = conn.execute('SELECT COUNT(*) FROM lahan').fetchone()[0]
    
    total_pendapatan = 0
    for t in laporan_transaksi:
        angka = ''.join(filter(str.isdigit, str(t['biaya'])))
        total_pendapatan += int(angka) if angka else 0

    # 2. MANAGE USERS (Ambil data user)
    try:
        daftar_users = conn.execute('SELECT id, email, role FROM users').fetchall()
    except:
        daftar_users = [] # Jika tabel belum ada, kirim list kosong

    # 3. VALIDATE HOST REGISTRATION
    lahan_pending = conn.execute('SELECT * FROM lahan WHERE is_verified = 0').fetchall()
    
    conn.close()

    # Kuncinya di sini: return harus di luar blok try/except
    return render_template('admin_dashboard.html', 
                            pending=lahan_pending, 
                            laporan=laporan_transaksi,
                            users=daftar_users, 
                            stats={'lahan': total_lahan, 'transaksi': len(laporan_transaksi), 'income': total_pendapatan})
@app.route('/admin/approve/<int:id>')
def approve_lahan(id):
    conn = get_db_connection()
    conn.execute('UPDATE lahan SET is_verified = 1 WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_dashboard'))

@app.route('/portal-admin-secret')
def portal_admin():
    # Mengatur session secara manual sebagai admin
    session['role'] = 'admin'
    session['user_email'] = 'admin@parkirpintar.com'
    # Mengarahkan langsung ke dashboard admin
    return redirect(url_for('admin_dashboard'))

@app.route('/checkout/<int:id>')
def checkout(id):
    if session.get('role') != 'host':
        return redirect(url_for('login'))

    conn = get_db_connection()
    # Mengubah status kendaraan agar slot parkir kembali bertambah (kosong)
    conn.execute('UPDATE riwayat SET status = "selesai" WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    
    # Kembali ke tab transaksi
    return redirect(url_for('host_dashboard', tab='transaksi'))

@app.route('/admin/setujui/<int:id>')
def setujui_lahan(id):
    conn = get_db_connection()
    conn.execute('UPDATE lahan SET is_verified = 1 WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/hapus/<int:id>')
def hapus_lahan(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM lahan WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_dashboard'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/driver/history')
def driver_history():
    conn = get_db_connection()
    history_db = conn.execute('SELECT * FROM riwayat ORDER BY id DESC').fetchall()
    conn.close()
    return render_template('driver_history.html', history=history_db)

@app.route('/tambah_lahan', methods=['POST'])
def tambah_lahan():
    nama = request.form.get('nama_lahan')
    alamat = request.form.get('alamat')
    harga = request.form.get('harga')
    fasilitas = request.form.get('fasilitas')
    jam_buka = request.form.get('jam_buka')
    jam_tutup = request.form.get('jam_tutup')
    kapasitas = request.form.get('kapasitas')

    conn = get_db_connection()
    conn.execute('''
        INSERT INTO lahan (nama_lahan, alamat, harga, fasilitas, jam_buka, jam_tutup, kapasitas, is_verified) 
        VALUES (?, ?, ?, ?, ?, ?, ?, 0)
    ''', (nama, alamat, harga, fasilitas, jam_buka, jam_tutup, kapasitas))
    conn.commit()
    conn.close()
    return redirect(url_for('host_dashboard', tab='lahan'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        # Logika pendaftaran bisa ditambahkan di sini nanti
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/driver/ticket/<int:id>')
def view_ticket(id):
    conn = get_db_connection()
    # Mengambil detail riwayat berdasarkan ID
    ticket = conn.execute('SELECT * FROM riwayat WHERE id = ?', (id,)).fetchone()
    conn.close()
    
    if ticket is None:
        return "Tiket tidak ditemukan", 404
        
    return render_template('ticket.html', ticket=ticket)

@app.route('/admin/delete_user/<int:id>')
def delete_user(id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    conn.execute('DELETE FROM users WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_dashboard'))

if __name__ == '__main__':
    app.run(debug=True)