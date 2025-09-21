import streamlit as st
import json
import os
from typing import List, Dict, Any
import google.generativeai as genai

# Konfigurasi halaman Streamlit
st.set_page_config(
    page_title="Chef Assistant - Asisten Koki Pribadi",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Inisialisasi session state untuk menyimpan riwayat percakapan
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

if "current_recipe" not in st.session_state:
    st.session_state.current_recipe = None

# Fungsi untuk menginisialisasi Gemini API
def initialize_gemini():
    """Inisialisasi Gemini API dengan kunci API"""
    api_key = st.sidebar.text_input(
        "Masukkan Gemini API Key:",
        type="password",
        help="Dapatkan API key dari https://makersuite.google.com/app/apikey"
    )
    
    if api_key:
        try:
            genai.configure(api_key=api_key)
            # Coba model yang berbeda untuk kompatibilitas
            try:
                # Coba model terbaru terlebih dahulu
                return genai.GenerativeModel('gemini-1.5-flash')
            except:
                try:
                    # Fallback ke model lama
                    return genai.GenerativeModel('gemini-1.0-pro')
                except:
                    # Fallback terakhir
                    return genai.GenerativeModel('gemini-pro')
        except Exception as e:
            st.error(f"Error menginisialisasi Gemini API: {str(e)}")
            return None
    return None

# Fungsi untuk membuat resep menggunakan Gemini API
def generate_recipe(user_input: str, model) -> Dict[str, Any]:
    """
    Membuat resep berdasarkan bahan makanan yang dimiliki pengguna menggunakan Gemini API
    
    Args:
        user_input: Input teks dari pengguna tentang bahan yang dimiliki
        model: Model Gemini yang sudah diinisialisasi
    
    Returns:
        Dictionary berisi detail resep yang dibuat
    """
    if not model:
        return {
            "error": "Gemini API tidak tersedia. Silakan masukkan API key di sidebar."
        }
    
    try:
        prompt = f"""
        Saya adalah seorang chef profesional. Berdasarkan bahan-bahan yang dimiliki pengguna, 
        buatkan resep masakan yang lezat dan mudah dibuat. 
        
        Bahan yang dimiliki: "{user_input}"
        
        WAJIB: Kembalikan HANYA JSON yang valid, tanpa teks tambahan atau markdown. 
        Format JSON yang harus dikembalikan:
        {{
            "title": "Nama Resep",
            "description": "Deskripsi singkat resep",
            "prep_time": "15",
            "cook_time": "20", 
            "servings": "2",
            "ingredients": [
                {{"name": "Nama bahan", "amount": "500", "unit": "gram"}},
                {{"name": "Nama bahan", "amount": "3", "unit": "sdm"}}
            ],
            "instructions": [
                "Langkah 1: ...",
                "Langkah 2: ...",
                "Langkah 3: ..."
            ],
            "tips": "Tips tambahan untuk membuat resep lebih lezat",
            "difficulty": "Mudah"
        }}
        
        Aturan:
        1. Gunakan bahan-bahan yang disebutkan pengguna sebagai bahan utama
        2. Tambahkan bumbu dan bahan pendukung yang umum ada di dapur
        3. Instruksi harus jelas dan mudah diikuti
        4. Sesuaikan tingkat kesulitan dengan bahan yang tersedia
        5. Berikan tips yang berguna
        6. Gunakan bahasa Indonesia yang mudah dipahami
        7. KEMBALIKAN HANYA JSON, TANPA TEKS LAIN
        """
        
        response = model.generate_content(prompt)
        
        # Debug: Tampilkan raw response untuk troubleshooting
        print(f"Raw Gemini response: {response.text}")
        
        # Parse JSON response
        try:
            # Bersihkan response dari markdown code blocks jika ada
            response_text = response.text.strip()
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            response_text = response_text.strip()
            
            recipe_data = json.loads(response_text)
            
            # Validasi struktur data
            required_fields = ["title", "ingredients", "instructions"]
            if all(field in recipe_data for field in required_fields):
                return recipe_data
            else:
                print(f"Missing required fields. Available: {list(recipe_data.keys())}")
                return {
                    "error": "Format resep tidak valid. Silakan coba lagi."
                }
                
        except json.JSONDecodeError as e:
            print(f"JSON Decode Error: {e}")
            print(f"Response text: {response.text}")
            
            # Fallback: Coba buat resep sederhana dari response text
            try:
                fallback_recipe = create_fallback_recipe(user_input, response.text)
                if fallback_recipe:
                    return fallback_recipe
            except:
                pass
            
            return {
                "error": f"Gagal memproses resep. Silakan coba lagi dengan input yang berbeda."
            }
            
    except Exception as e:
        return {
            "error": f"Error membuat resep: {str(e)}"
        }

# Fungsi fallback untuk membuat resep sederhana
def create_fallback_recipe(user_input: str, response_text: str) -> Dict[str, Any]:
    """
    Membuat resep sederhana dari response text jika JSON parsing gagal
    
    Args:
        user_input: Input pengguna
        response_text: Response text dari Gemini
    
    Returns:
        Dictionary berisi resep sederhana
    """
    try:
        # Ekstrak bahan dari input pengguna
        ingredients_list = []
        if "ayam" in user_input.lower():
            ingredients_list.append({"name": "Ayam", "amount": "500", "unit": "gram"})
        if "cabai" in user_input.lower():
            ingredients_list.append({"name": "Cabai merah", "amount": "5", "unit": "buah"})
        if "kecap" in user_input.lower():
            ingredients_list.append({"name": "Kecap manis", "amount": "3", "unit": "sdm"})
        
        # Tambahkan bumbu dasar
        ingredients_list.extend([
            {"name": "Bawang putih", "amount": "3", "unit": "siung"},
            {"name": "Bawang merah", "amount": "2", "unit": "siung"},
            {"name": "Garam", "amount": "1", "unit": "sdt"},
            {"name": "Merica", "amount": "1/2", "unit": "sdt"},
            {"name": "Minyak goreng", "amount": "2", "unit": "sdm"}
        ])
        
        # Buat resep sederhana
        recipe = {
            "title": "Resep Sederhana dengan Bahan Tersedia",
            "description": f"Resep lezat yang dibuat dari bahan yang Anda miliki: {user_input}",
            "prep_time": "15",
            "cook_time": "20",
            "servings": "2",
            "ingredients": ingredients_list,
            "instructions": [
                "Siapkan semua bahan dan cuci bersih",
                "Potong ayam menjadi potongan kecil",
                "Iris tipis bawang putih dan bawang merah",
                "Panaskan minyak dalam wajan",
                "Tumis bawang putih dan bawang merah hingga harum",
                "Masukkan ayam, masak hingga berubah warna",
                "Tambahkan cabai, kecap, garam, dan merica",
                "Aduk rata dan masak hingga matang",
                "Koreksi rasa dan sajikan hangat"
            ],
            "tips": "Pastikan ayam matang sempurna sebelum disajikan. Anda bisa menambahkan sayuran lain jika ada.",
            "difficulty": "Mudah"
        }
        
        return recipe
        
    except Exception as e:
        print(f"Fallback recipe creation failed: {e}")
        return None


# Fungsi untuk menampilkan resep
def display_recipe(recipe: Dict[str, Any]):
    """
    Menampilkan resep dalam format yang rapi
    
    Args:
        recipe: Dictionary berisi data resep
    """
    with st.container():
        # Header resep
        st.markdown(f"## 🍽️ {recipe.get('title', 'Resep Tanpa Judul')}")
        
        # Deskripsi resep
        if recipe.get('description'):
            st.markdown(f"*{recipe['description']}*")
        
        # Informasi dasar resep
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("⏱️ Persiapan", f"{recipe.get('prep_time', 'N/A')} menit")
        with col2:
            st.metric("🔥 Memasak", f"{recipe.get('cook_time', 'N/A')} menit")
        with col3:
            st.metric("👥 Porsi", f"{recipe.get('servings', 'N/A')} porsi")
        with col4:
            difficulty = recipe.get('difficulty', 'N/A')
            if difficulty == 'Mudah':
                st.metric("📊 Tingkat", "🟢 Mudah")
            elif difficulty == 'Sedang':
                st.metric("📊 Tingkat", "🟡 Sedang")
            elif difficulty == 'Sulit':
                st.metric("📊 Tingkat", "🔴 Sulit")
            else:
                st.metric("📊 Tingkat", difficulty)
        
        st.markdown("---")
        
        # Bahan-bahan
        st.markdown("### 🥘 Bahan-bahan:")
        ingredients = recipe.get('ingredients', [])
        if ingredients:
            for i, ingredient in enumerate(ingredients, 1):
                if isinstance(ingredient, dict):
                    name = ingredient.get('name', '')
                    amount = ingredient.get('amount', '')
                    unit = ingredient.get('unit', '')
                    if amount and unit:
                        st.markdown(f"{i}. **{name}** - {amount} {unit}")
                    else:
                        st.markdown(f"{i}. **{name}**")
                else:
                    st.markdown(f"{i}. {ingredient}")
        else:
            st.markdown("Bahan-bahan tidak tersedia")
        
        st.markdown("---")
        
        # Instruksi
        st.markdown("### 👨‍🍳 Cara Membuat:")
        instructions = recipe.get('instructions', [])
        if instructions:
            for i, instruction in enumerate(instructions, 1):
                st.markdown(f"**{i}.** {instruction}")
        else:
            st.markdown("Instruksi tidak tersedia")
        
        # Tips
        if recipe.get('tips'):
            st.markdown("---")
            st.markdown("### 💡 Tips:")
            st.info(recipe['tips'])
        
        st.markdown("---")

# Antarmuka utama Streamlit
def main():
    # Header aplikasi
    st.title("Chef Assistant")
    st.markdown("""
    Selamat datang di Chef Assistant! Saya akan membantu Anda membuat resep lezat 
    berdasarkan bahan-bahan yang Anda miliki. Cukup masukkan bahan-bahan yang ada di 
    dapur Anda, dan saya akan membuatkan resep yang cocok untuk Anda!
    """)
    
    # Sidebar untuk konfigurasi API
    st.sidebar.header("⚙️ Konfigurasi API")
    
    # Inisialisasi Gemini
    gemini_model = initialize_gemini()
    
    # Status API
    st.sidebar.markdown("### Status API")
    if gemini_model:
        st.sidebar.success("✅ Gemini API: Terhubung")
    else:
        st.sidebar.error("❌ Gemini API: Belum dikonfigurasi")
    
    # Tips penggunaan
    st.sidebar.markdown("### 💡 Tips Penggunaan")
    st.sidebar.markdown("""
    **Input yang Baik:**
    - "Saya punya ayam, cabai, dan kecap"
    - "Ada ikan, tomat, dan bawang di kulkas"
    - "Saya punya tahu, tempe, dan sayuran segar"
    
    **Hindari:**
    - Input terlalu singkat: "ayam"
    - Input terlalu kompleks: "Saya punya 50 jenis bahan..."
    - Input dalam bahasa asing
    """)
    
    # Input pengguna
    st.header("🍽️ Masukkan Bahan-bahan Anda")
    user_input = st.text_area(
        "Tuliskan bahan-bahan yang Anda miliki:",
        placeholder="Contoh: Saya punya ayam, kentang, bawang merah, dan tomat...",
        height=100,
        help="Jelaskan bahan-bahan yang Anda miliki dengan detail. Semakin spesifik, semakin baik resep yang akan dibuat!"
    )
    
    # Tombol untuk membuat resep
    if st.button("👨‍🍳 Buat Resep", type="primary"):
        if not user_input.strip():
            st.warning("Silakan masukkan bahan-bahan yang Anda miliki terlebih dahulu!")
        elif not gemini_model:
            st.error("Gemini API belum dikonfigurasi. Silakan masukkan API key di sidebar.")
        else:
            with st.spinner("Chef AI sedang membuat resep untuk Anda..."):
                # Simpan input ke chat history
                st.session_state.chat_history.append({
                    "type": "user",
                    "content": user_input
                })
                
                # Buat resep menggunakan Gemini
                recipe = generate_recipe(user_input, gemini_model)
                
                if "error" in recipe:
                    st.error(recipe["error"])
                    st.session_state.chat_history.append({
                        "type": "assistant",
                        "content": recipe["error"]
                    })
                    
                    # Tampilkan informasi debug untuk troubleshooting
                    with st.expander("🔧 Debug Information"):
                        st.write("**Input yang diberikan:**", user_input)
                        st.write("**Error yang terjadi:**", recipe["error"])
                        st.write("**Saran:** Coba gunakan input yang lebih spesifik, contoh:")
                        st.write("- 'Saya punya ayam 500 gram, cabai merah 5 buah, dan kecap manis'")
                        st.write("- 'Ada daging sapi, wortel, dan kentang di kulkas'")
                else:
                    st.session_state.current_recipe = recipe
                    st.session_state.chat_history.append({
                        "type": "assistant",
                        "content": f"Resep '{recipe.get('title', 'Resep Lezat')}' berhasil dibuat! Silakan lihat detail resep di bawah ini."
                    })
                    st.success("🎉 Resep berhasil dibuat! Scroll ke bawah untuk melihat detail lengkap.")
    
    # Tampilkan riwayat percakapan
    if st.session_state.chat_history:
        st.header("💬 Riwayat Percakapan")
        for message in st.session_state.chat_history:
            if message["type"] == "user":
                st.markdown(f"**Anda:** {message['content']}")
            else:
                st.markdown(f"**Chef Assistant:** {message['content']}")
        st.markdown("---")
    
    # Tampilkan resep yang dibuat
    if st.session_state.current_recipe:
        st.header("🍳 Resep yang Dibuat")
        display_recipe(st.session_state.current_recipe)
    
    # Tombol untuk reset
    if st.button("🔄 Reset Percakapan"):
        st.session_state.chat_history = []
        st.session_state.current_recipe = None
        st.rerun()

if __name__ == "__main__":
    main()
