import streamlit as st
import pandas as pd
import re
from datetime import datetime
from io import StringIO

st.title("🔢 Pemisahan Data Customer dengan Invoice")
st.write("Aplikasi untuk memisahkan informasi customer dan generate invoice berdasarkan Customer Asli")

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
        col1, col2, col3, col4, col5, col6 = st.columns(6)

        with col1:
            nama_produk_col = st.selectbox("Pilih kolom Nama Produk", actual_columns, index=0)
        with col2:
            qty_col = st.selectbox("Pilih kolom Quantity", actual_columns, index=2 if len(actual_columns) > 2 else 0)
        with col3:
            cust_col = st.selectbox("Pilih kolom Customer Asli*", actual_columns, index=3 if len(actual_columns) > 3 else 0)
        with col4:
            tanggal_col = st.selectbox("Pilih kolom Tanggal*", actual_columns, index=4 if len(actual_columns) > 4 else 0)
        with col5:
            detail_cust_col = st.selectbox("Pilih kolom Detail Customer (opsional)", [""] + actual_columns, index=0)
        with col6:
            merek_col = st.selectbox("Pilih kolom Merek (opsional)", [""] + actual_columns, index=0)

        # Proses data ketika tombol ditekan
        if st.button("Proses Data dan Generate Invoice"):
            with st.spinner('Memproses data...'):
                # Rename columns untuk memudahkan pemrosesan
                rename_mapping = {
                    nama_produk_col: 'Nama_Produk',
                    qty_col: 'Qty',
                    cust_col: 'Customer_Asli',
                    tanggal_col: 'Tanggal'
                }

                if detail_cust_col:
                    rename_mapping[detail_cust_col] = 'Detail_Customer'
                if merek_col:
                    rename_mapping[merek_col] = 'Merek'

                df_renamed = df.rename(columns=rename_mapping)

                # Konversi tanggal ke format yang konsisten
                try:
                    # Simpan tanggal asli sebelum konversi
                    df_renamed['Tanggal_Raw'] = df_renamed['Tanggal'].astype(str)

                    # Coba konversi format YYYYMMDD
                    df_renamed['Tanggal'] = pd.to_datetime(
                        df_renamed['Tanggal'],
                        format='%Y%m%d',
                        errors='coerce'
                    )

                    # Jika ada yang gagal, coba format lain
                    if df_renamed['Tanggal'].isna().any():
                        df_renamed['Tanggal'] = pd.to_datetime(
                            df_renamed['Tanggal'],
                            errors='coerce'
                        )

                    # Format output YYYY-MM-DD
                    df_renamed['Tanggal_Formatted'] = df_renamed['Tanggal'].dt.strftime('%Y-%m-%d')

                except Exception as e:
                    st.error(f"Error konversi tanggal: {str(e)}")
                    df_renamed['Tanggal_Formatted'] = df_renamed['Tanggal'].astype(str)

                # Hapus baris dengan nilai kosong di kolom penting
                available_columns = [col for col in ['Nama_Produk', 'Qty', 'Customer_Asli', 'Tanggal']
                                   if col in df_renamed.columns]
                df_cleaned = df_renamed.dropna(subset=available_columns).copy()

                # List untuk menyimpan baris yang telah diproses
                expanded_rows = []

                for index, row in df_cleaned.iterrows():
                    product_name = row.get('Nama_Produk', '')
                    total_qty = row.get('Qty', 0)
                    cust_asli = str(row.get('Customer_Asli', ''))
                    detail_cust = str(row.get('Detail_Customer', '')) if 'Detail_Customer' in df_renamed.columns else ''
                    tanggal = row.get('Tanggal_Formatted', '')
                    tanggal_raw = row.get('Tanggal_Raw', '')
                    merek = str(row.get('Merek', '')) if 'Merek' in df_renamed.columns else ''

                    # Gunakan Detail Customer jika ada, jika tidak gunakan Customer Asli
                    cust_info = detail_cust if detail_cust else cust_asli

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
                                'Tanggal': tanggal,
                                'Tanggal_Raw': tanggal_raw,
                                'Customer_Asli': cust_asli,
                                'Nama_Produk': product_name,
                                'Quantity': allocation['qty'],
                                'Customer_Detail': allocation['customer'],
                                'Merek': merek,
                                'Detail_Raw': cust_info
                            })
                    else:
                        # Jika tidak ada pola yang cocok, pertahankan baris aslinya
                        expanded_rows.append({
                            'Tanggal': tanggal,
                            'Tanggal_Raw': tanggal_raw,
                            'Customer_Asli': cust_asli,
                            'Nama_Produk': product_name,
                            'Quantity': total_qty,
                            'Customer_Detail': cust_info,
                            'Merek': merek,
                            'Detail_Raw': cust_info
                        })

                # Buat DataFrame dari baris yang telah diproses
                result_df = pd.DataFrame(expanded_rows)

                # Generate nomor invoice otomatis berdasarkan Customer Asli + Tanggal_Raw
                invoice_counter = 1
                invoice_map = {}
                invoice_numbers = []

                for index, row in result_df.iterrows():
                    # Gunakan Tanggal_Raw (format asli) untuk generate invoice
                    key = f"{row['Customer_Asli']}_{row['Tanggal_Raw']}"
                    if key not in invoice_map:
                        # Gunakan tahun dan bulan dari tanggal raw
                        try:
                            dt = datetime.strptime(row['Tanggal_Raw'], '%Y%m%d')
                            inv_date = dt.strftime('%Y%m')
                        except:
                            inv_date = datetime.now().strftime('%Y%m')

                        invoice_map[key] = f"INV-{inv_date}-{invoice_counter:03d}"
                        invoice_counter += 1
                    invoice_numbers.append(invoice_map[key])

                result_df['Invoice'] = invoice_numbers

                # Urutkan kolom
                result_df = result_df[['Invoice', 'Tanggal', 'Customer_Asli', 'Customer_Detail',
                                     'Nama_Produk', 'Quantity', 'Merek', 'Detail_Raw', 'Tanggal_Raw']]

                # Tampilkan hasil
                st.subheader("Hasil Pemrosesan dengan Invoice")
                st.write(result_df)

                # Hitung total per invoice (berdasarkan Customer Asli)
                st.subheader("Ringkasan per Invoice (Berdasarkan Customer Asli)")
                summary_df = result_df.groupby(['Invoice', 'Tanggal', 'Customer_Asli', 'Merek']).agg({
                    'Quantity': 'sum',
                    'Nama_Produk': lambda x: ', '.join(x.unique()),
                    'Customer_Detail': lambda x: ', '.join(x.unique())
                }).reset_index()
                st.write(summary_df)

                # Konversi ke CSV untuk diunduh
                csv = result_df.to_csv(index=False, encoding='utf-8-sig')
                csv_summary = summary_df.to_csv(index=False, encoding='utf-8-sig')

                # Tombol unduh
                col1, col2 = st.columns(2)
                with col1:
                    st.download_button(
                        label="Unduh Detail Lengkap (CSV)",
                        data=csv,
                        file_name='detail_transaksi.csv',
                        mime='text/csv'
                    )
                with col2:
                    st.download_button(
                        label="Unduh Ringkasan Invoice (CSV)",
                        data=csv_summary,
                        file_name='ringkasan_invoice.csv',
                        mime='text/csv'
                    )

                st.success("Proses selesai! Invoice telah digenerate berdasarkan Customer Asli.")

    except Exception as e:
        st.error(f"Terjadi kesalahan: {str(e)}")
