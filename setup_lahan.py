import sqlite3
conn = sqlite3.connect('database.db')
conn.execute('CREATE TABLE IF NOT EXISTS lahan (id INTEGER PRIMARY KEY AUTOINCREMENT, nama_lahan TEXT, alamat TEXT, harga INTEGER, status TEXT DEFAULT "Tersedia", fasilitas TEXT)')
conn.close()
print("Tabel lahan siap!")