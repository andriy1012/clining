import streamlit as st
import pandas as pd
import re
from io import StringIO

st.title("🔢 Pemisahan Data Customer")
st.write("Aplikasi untuk memisahkan informasi customer dari data penjualan")

# Upload file
uploaded_file = st.file_uploader("Unggah file Excel atau CSV", type=['xlsx', 'csv'])

if uploaded_file is not None:
    try:
        # Baca file berdasarkan ekstensi
        if uploaded_file.name.endswith('.xlsx'):
            df = pd.read_excel(uploaded_file)
        else:
            df = pd.read_csv(uploaded_file)

        # Tampilkan data asli
        st.subheader("Data Asli")
        st.write(df.head())

        # Dapatkan nama kolom aktual
        actual_columns = list(df.columns)

        # Buat widget untuk pemetaan kolom
        st.subheader("Pemetaan Kolom")
        col1, col2, col3, col4, col5 = st.columns(5)

        with col1:
            nama_produk_col = st.selectbox("Pilih kolom Nama Produk", actual_columns, index=0)
        with col2:
            qty_col = st.selectbox("Pilih kolom Quantity", actual_columns, index=2 if len(actual_columns) > 2 else 0)
        with col3:
            cust_col = st.selectbox("Pilih kolom Customer", actual_columns, index=3 if len(actual_columns) > 3 else 0)
        with col4:
            tanggal_col = st.selectbox("Pilih kolom Tanggal (opsional)", [""] + actual_columns, index=0)
        with col5:
            merek_col = st.selectbox("Pilih kolom Merek (opsional)", [""] + actual_columns, index=0)

        # Proses data ketika tombol ditekan
        if st.button("Proses Data"):
            with st.spinner('Memproses data...'):
                # Rename columns untuk memudahkan pemrosesan
                rename_mapping = {
                    nama_produk_col: 'Nama Produk',
                    qty_col: 'qty',
                    cust_col: 'cust'
                }

                if tanggal_col:
                    rename_mapping[tanggal_col] = 'Tanggal'
                if merek_col:
                    rename_mapping[merek_col] = 'Merek'

                df_renamed = df.rename(columns=rename_mapping)

                # Hapus baris dengan nilai kosong di kolom penting
                available_columns = [col for col in ['Nama Produk', 'qty', 'cust'] if col in df_renamed.columns]
                df_cleaned = df_renamed.dropna(subset=available_columns).copy()

                # List untuk menyimpan baris yang telah diproses
                expanded_rows = []

                for index, row in df_cleaned.iterrows():
                    product_name = row.get('Nama Produk', '')
                    total_qty = row.get('qty', 0)
                    cust_info = str(row.get('cust', ''))
                    tanggal = str(row.get('Tanggal', '')) if 'Tanggal' in df_renamed.columns else ''
                    merek = str(row.get('Merek', '')) if 'Merek' in df_renamed.columns else ''

                    # Cek jika kolom customer hanya berisi angka
                    if re.fullmatch(r'\d+', cust_info.strip()):
                        # Prioritaskan kolom Tanggal, lalu Merek jika kolom Tanggal kosong
                        cust_info = tanggal if tanggal else merek if merek else cust_info

                    # Pola untuk mencocokkan jumlah + KG + nama customer
                    pattern = r'(\d+)\s*KG\s*[^,]*?([A-Z][A-Z\s]+?)(?=,|$|SISA)'
                    matches = re.findall(pattern, cust_info)

                    if len(matches) > 0:
                        total_allocated = 0
                        customer_allocations = []

                        # Proses setiap pasangan jumlah-customer yang ditemukan
                        for qty_str, customer in matches:
                            qty = int(qty_str)
                            total_allocated += qty
                            customer_name = customer.strip()
                            customer_allocations.append({
                                'customer': customer_name,
                                'qty': qty
                            })

                        # Cek sisa quantity yang belum dialokasikan
                        remaining_qty = total_qty - total_allocated

                        if remaining_qty > 0:
                            # Cari nama customer setelah kata SISA
                            sisa_pattern = r'SISA.*?([A-Z][A-Z\s]+?)(?:\s|$)'
                            sisa_match = re.search(sisa_pattern, cust_info)
                            if sisa_match:
                                sisa_customer = sisa_match.group(1).strip()
                                customer_allocations.append({
                                    'customer': sisa_customer,
                                    'qty': remaining_qty
                                })

                        # Tambahkan semua alokasi customer sebagai baris terpisah
                        for allocation in customer_allocations:
                            expanded_rows.append({
                                'Nama Produk': product_name,
                                'Quantity': allocation['qty'],
                                'Customer': allocation['customer'],
                                'Tanggal': tanggal,
                                'Merek': merek
                            })
                    else:
                        # Jika tidak ada pola yang cocok, pertahankan baris aslinya
                        expanded_rows.append({
                            'Nama Produk': product_name,
                            'Quantity': total_qty,
                            'Customer': cust_info,
                            'Tanggal': tanggal,
                            'Merek': merek
                        })

                # Buat DataFrame dari baris yang telah diproses
                result_df = pd.DataFrame(expanded_rows)

                # Tampilkan hasil
                st.subheader("Hasil Pemrosesan")
                st.write(result_df)

                # Konversi ke CSV untuk diunduh
                csv = result_df.to_csv(index=False).encode('utf-8')

                # Tombol unduh
                st.download_button(
                    label="Unduh Hasil sebagai CSV",
                    data=csv,
                    file_name='data_customer_diproses.csv',
                    mime='text/csv'
                )

                st.success("Proses selesai! Anda bisa mengunduh hasilnya.")

    except Exception as e:
        st.error(f"Terjadi kesalahan: {str(e)}")
