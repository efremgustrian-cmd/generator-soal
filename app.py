import os
import streamlit as st
from groq import Groq
from pypdf import PdfReader
from dotenv import load_dotenv

load_dotenv()  # membaca file .env (untuk lokal)

# ---------- Konfigurasi ----------
MODEL = "openai/gpt-oss-120b"   # cek daftar model terbaru di console.groq.com
MAX_CHARS = 12000                   # batas teks agar tidak melebihi limit token

st.set_page_config(page_title="Asisten Pembuat Soal", page_icon="📝", layout="wide")


def get_api_key():
    """Ambil API key: st.secrets (cloud) dulu, lalu .env (lokal)."""
    try:
        return st.secrets["GROQ_API_KEY"]
    except Exception:
        return os.getenv("GROQ_API_KEY")


def extract_pdf_text(uploaded_file):
    reader = PdfReader(uploaded_file)
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def build_system_prompt(jenis, jumlah, bloom):
    return f"""Kamu adalah guru ahli penyusun soal evaluasi pembelajaran.
Tugasmu: buat {jumlah} soal {jenis} berdasarkan materi yang diberikan.

ATURAN:
1. Gunakan hanya informasi dari materi. Jangan mengarang fakta di luar materi.
2. Tingkat kognitif (Taksonomi Bloom): {bloom}.
3. Setiap soal wajib memuat: nomor, soal, opsi A-D (jika pilihan ganda),
   kunci jawaban, penjelasan singkat, dan label level Bloom.
4. Gunakan Bahasa Indonesia yang baku dan jelas.
5. Format output dengan Markdown yang rapi."""


def generate_questions(api_key, materi, jenis, jumlah, bloom, temperature):
    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=MODEL,
        temperature=temperature,
        messages=[
            {"role": "system", "content": build_system_prompt(jenis, jumlah, bloom)},
            {"role": "user", "content": f"MATERI:\n{materi[:MAX_CHARS]}"},
        ],
    )
    return response.choices[0].message.content


# ---------- Sidebar: pengaturan ----------
with st.sidebar:
    st.header("⚙️ Pengaturan")
    jenis = st.selectbox("Jenis soal", ["Pilihan Ganda", "Esai"])
    jumlah = st.slider("Jumlah soal", 1, 10, 5)
    bloom = st.selectbox(
        "Level Taksonomi Bloom",
        ["C1 - Mengingat", "C2 - Memahami", "C3 - Menerapkan",
         "C4 - Menganalisis", "C5 - Mengevaluasi", "C6 - Mencipta",
         "Campuran (C1-C4)"],
    )
    temperature = st.slider("Temperature (kreativitas)", 0.0, 1.0, 0.4, 0.1,
                            help="Rendah = konsisten/faktual, tinggi = lebih bervariasi")

# ---------- Halaman utama ----------
st.title("📝 Asisten Pembuat Soal & Evaluasi Otomatis")
st.markdown("""
**Cara pakai:**
1. Atur jenis, jumlah, dan level soal di sidebar.
2. Tempel ringkasan materi **atau** unggah file PDF.
3. Klik **Generate Soal** dan tunggu hasilnya.
""")
st.caption(f"Key terbaca: {(get_api_key() or 'KOSONG')[:8]}... (panjang: {len(get_api_key() or '')})")

tab_input, tab_info = st.tabs(["📥 Input Materi", "ℹ️ Tentang Aplikasi"])

with tab_input:
    col1, col2 = st.columns(2)
    with col1:
        teks = st.text_area("Tempel ringkasan materi di sini", height=250)
    with col2:
        file_pdf = st.file_uploader("Atau unggah PDF", type=["pdf"])

    if st.button("🚀 Generate Soal", type="primary"):
        api_key = get_api_key()
        materi = teks.strip()

        if file_pdf is not None:
            try:
                materi = extract_pdf_text(file_pdf).strip()
            except Exception as e:
                st.error(f"Gagal membaca PDF: {e}")
                st.stop()

        if not api_key:
            st.error("API Key belum dikonfigurasi. Cek .env atau st.secrets.")
        elif not materi:
            st.warning("Materi masih kosong. Isi teks atau unggah PDF dulu.")
        else:
            if len(materi) > MAX_CHARS:
                st.info(f"Materi dipotong menjadi {MAX_CHARS} karakter pertama.")
            with st.spinner("Model sedang menyusun soal..."):
                try:
                    hasil = generate_questions(api_key, materi, jenis, jumlah,
                                               bloom, temperature)
                    st.success("Soal berhasil dibuat!")
                    st.markdown(hasil)
                    st.download_button("💾 Unduh hasil (.md)", hasil,
                                       file_name="soal.md")
                except Exception as e:
                    st.error(f"Gagal menghubungi API: {e}")

with tab_info:
    st.write(f"Model: `{MODEL}` via Groq API. Hasil AI perlu diverifikasi guru "
             "sebelum digunakan.")