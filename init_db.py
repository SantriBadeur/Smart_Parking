import sqlite3

def reset_database():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    # 1. Hapus tabel lama agar struktur baru bisa diterapkan
    cursor.execute('DROP TABLE IF EXISTS lahan')
    cursor.execute('DROP TABLE IF EXISTS riwayat')
    cursor.execute('DROP TABLE IF EXISTS users') # Tambahkan ini
    
    # 2. Buat tabel lahan (Validate Host Registration)
    cursor.execute('''
        CREATE TABLE lahan (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nama_lahan TEXT NOT NULL,
            alamat TEXT NOT NULL,
            harga INTEGER NOT NULL,
            kapasitas INTEGER DEFAULT 10,
            jam_buka TEXT DEFAULT '08:00',
            jam_tutup TEXT DEFAULT '22:00',
            fasilitas TEXT,
            is_verified INTEGER DEFAULT 0
        )
    ''')

    # 3. Buat tabel riwayat (View Transaction Reports)
    cursor.execute('''
        CREATE TABLE riwayat (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tempat TEXT NOT NULL,
            tanggal TEXT NOT NULL,
            biaya TEXT NOT NULL,
            plat TEXT NOT NULL,
            status TEXT DEFAULT 'masuk'
        )
    ''')

    # 4. Buat tabel users (Manage Users)
    cursor.execute('''
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'driver'
        )
    ''')
    
    # 5. Masukkan data contoh untuk Admin & User
    # Password di sini contoh saja, sebaiknya di-hash jika untuk produksi
    cursor.execute("INSERT INTO users (email, password, role) VALUES ('admin@parkir.com', 'admin123', 'admin')")
    cursor.execute("INSERT INTO users (email, password, role) VALUES ('host@gmail.com', 'host123', 'host')")
    cursor.execute("INSERT INTO users (email, password, role) VALUES ('driver@gmail.com', 'driver123', 'driver')")

    # 6. Masukkan data riwayat contoh
    cursor.execute('''
        INSERT INTO riwayat (tempat, tanggal, biaya, plat, status) 
        VALUES ('jonggol', '19 Dec 2025, 19:00', 'Rp 8.000', 'B 123 ABC', 'masuk')
    ''')
    
    conn.commit()
    conn.close()
    print("Database sudah fresh dengan tabel USERS, lengkap, dan siap digunakan!")

if __name__ == "__main__":
    reset_database()