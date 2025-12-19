import sqlite3

def hapus_sudirman():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    # Menghapus semua riwayat yang mengandung nama 'Sudirman'
    cursor.execute("DELETE FROM riwayat WHERE tempat LIKE '%Sudirman%'")
    
    conn.commit()
    conn.close()
    print("Data Sudirman berhasil dihapus dari database!")

if __name__ == '__main__':
    hapus_sudirman()