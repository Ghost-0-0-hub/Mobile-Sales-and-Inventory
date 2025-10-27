import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime

# ===========================
# --- APP CONFIGURATION ---
# ===========================
st.set_page_config(page_title="📱 Mobile Sales & Inventory", layout="wide")
st.title("📱 Mobile Sales, Purchase & Inventory Dashboard")

# ===========================
# --- DATABASE FUNCTIONS ---
# ===========================
def init_db():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            brand TEXT,
            model TEXT,
            imei TEXT,
            purchase_price REAL,
            sale_price REAL,
            status TEXT,
            date_added TEXT
        )
    ''')
    conn.commit()
    conn.close()

def fetch_inventory():
    conn = sqlite3.connect("database.db")
    df = pd.read_sql_query("SELECT * FROM inventory", conn)
    conn.close()
    return df

def add_purchase(brand, model, imei, purchase_price):
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute('''
        INSERT INTO inventory (brand, model, imei, purchase_price, sale_price, status, date_added)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (brand, model, imei, purchase_price, 0, "Available", datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    conn.close()

def record_sale(imei, sale_price):
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute('''
        UPDATE inventory
        SET sale_price = ?, status = ?
        WHERE imei = ? AND status != 'Sold'
    ''', (sale_price, "Sold", imei))
    conn.commit()
    conn.close()

def delete_inventory(ids):
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    for item_id in ids:
        c.execute('DELETE FROM inventory WHERE id = ?', (item_id,))
    conn.commit()
    conn.close()

# ===========================
# --- INITIALIZE DATABASE ---
# ===========================
init_db()

# ===========================
# --- TABS ---
# ===========================
sales_tab, purchase_tab, inventory_tab = st.tabs(["💰 Sales", "📦 Purchases", "📋 Inventory"])

# --- SALES TAB ---
with sales_tab:
    st.subheader("💰 Record a Sale")

    inv = fetch_inventory()
    available = inv[inv["status"] == "Available"]

    st.markdown("### 1: Sell from Existing Inventory")
    if available.empty:
        st.warning("No available phones in inventory.")
    else:
        with st.form("existing_sale_form"):
            imei_to_sell = st.selectbox("Select IMEI to Sell", available["imei"])
            sale_price = st.number_input("Enter Sale Price (PKR)", min_value=0, key="existing_sale_price")
            submit_sale_existing = st.form_submit_button("💸 Record Sale from Inventory")
        if submit_sale_existing:
            record_sale(imei_to_sell, sale_price)
            st.success(f"✅ Sale recorded for IMEI {imei_to_sell} at Rs. {sale_price:,.0f}")

    st.divider()

    st.markdown("### Option 2: Quick Sale Entry (Without Inventory Record)")
    with st.form("manual_sale_form"):
        col1, col2 = st.columns(2)
        with col1:
            brand = st.text_input("Brand")
            model = st.text_input("Model")
        with col2:
            imei = st.text_input("IMEI")
            purchase_price = st.number_input("Estimated Purchase Price (PKR)", min_value=0)
            sale_price = st.number_input("Sale Price (PKR)", min_value=0, key="manual_sale_price")
        submit_manual = st.form_submit_button("💾 Add Quick Sale")

    if submit_manual:
        if not (brand and model and imei and sale_price):
            st.error("⚠️ Please fill all fields before submitting.")
        else:
            conn = sqlite3.connect("database.db")
            c = conn.cursor()
            c.execute('''
                INSERT INTO inventory (brand, model, imei, purchase_price, sale_price, status, date_added)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (brand, model, imei, purchase_price, sale_price, "Sold", datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
            conn.commit()
            conn.close()
            st.success(f"✅ Quick Sale added for {brand} {model} at Rs. {sale_price:,.0f}")

    st.divider()
    st.subheader("🧾 Sales History")

    inv = fetch_inventory()
    sold_items = inv[inv["status"] == "Sold"]

    if not sold_items.empty:
        sold_items["Profit"] = sold_items["sale_price"] - sold_items["purchase_price"]
        st.dataframe(
            sold_items[["brand", "model", "imei", "purchase_price", "sale_price", "Profit", "date_added"]],
            use_container_width=True
        )
        total_profit = sold_items["Profit"].sum()
        st.metric("💵 Total Profit", f"Rs. {total_profit:,.0f}")
    else:
        st.info("No sales recorded yet.")
        
# --- PURCHASE TAB ---
with purchase_tab:
    st.subheader("📦 Add a New Purchase")
    with st.form("purchase_form"):
        col1, col2 = st.columns(2)
        with col1:
            brand = st.text_input("Brand (e.g. Samsung)")
            model = st.text_input("Model (e.g. Galaxy S23)")
        with col2:
            imei = st.text_input("IMEI Number")
            purchase_price = st.number_input("Purchase Price (PKR)", min_value=0)
        submit = st.form_submit_button("Add to Inventory")

    if submit:
        if not (brand and model and imei and purchase_price):
            st.error("Please fill all fields.")
        else:
            add_purchase(brand, model, imei, purchase_price)
            st.success(f"📦 {brand} {model} added to inventory!")

    st.divider()
    st.subheader("🧾 Recent Purchases")
    inv = fetch_inventory()
    recent = inv.sort_values("id", ascending=False).head(10)
    st.dataframe(recent[["brand", "model", "imei", "purchase_price", "status", "date_added"]],
                 use_container_width=True)

# --- INVENTORY TAB ---
with inventory_tab:
    st.subheader("📋 Current Inventory Overview")

    inv = fetch_inventory()
    total_items = len(inv)
    sold = len(inv[inv["status"] == "Sold"])
    available = len(inv[inv["status"] == "Available"])
    total_value = inv["purchase_price"].sum()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("📱 Total Items", total_items)
    c2.metric("🟢 Available", available)
    c3.metric("🔴 Sold", sold)
    c4.metric("💰 Total Purchase Value", f"Rs. {total_value:,.0f}")

    st.divider()

    st.subheader("Manage Inventory")
    if inv.empty:
        st.info("No inventory data yet.")
    else:
        selected = st.multiselect("Select items to remove", inv["id"].tolist())
        if st.button("❌ Delete Selected"):
            if selected:
                delete_inventory(selected)
                st.success(f"🗑️ Deleted {len(selected)} item(s) from inventory.")
            else:
                st.warning("Please select at least one item to delete.")

        # Filter dropdowns
        col1, col2 = st.columns(2)
        with col1:
            brand_filter = st.selectbox("Filter by Brand", ["All"] + inv["brand"].dropna().unique().tolist())
        with col2:
            status_filter = st.selectbox("Filter by Status", ["All", "Available", "Sold"])

        filtered = inv.copy()
        if brand_filter != "All":
            filtered = filtered[filtered["brand"] == brand_filter]
        if status_filter != "All":
            filtered = filtered[filtered["status"] == status_filter]

        st.dataframe(filtered[["id", "brand", "model", "imei", "purchase_price", "sale_price", "status", "date_added"]],
                     use_container_width=True)
        st.divider()
        st.subheader("⚙️ Inventory Management")
        
        with st.expander("Danger Zone - Reset Inventory"):
            st.warning("⚠️ This action cannot be undone. Proceed carefully.")
            reset_option = st.radio(
                "Choose what to reset:",
                ["Delete All Records", "Delete Only Sold Phones", "Cancel"],
                index=2,
                horizontal=True
            )
        
            if reset_option != "Cancel":
                confirm = st.checkbox("I understand this will permanently delete the selected records.")
                if confirm:
                    if st.button("🚨 Confirm Reset"):
                        conn = sqlite3.connect("database.db")
                        c = conn.cursor()
                        if reset_option == "Delete Only Sold Phones":
                            c.execute("DELETE FROM inventory WHERE status='Sold'")
                            st.success("✅ All sold phones have been removed.")
                        elif reset_option == "Delete All Records":
                            c.execute("DELETE FROM inventory")
                            st.success("✅ Entire inventory has been cleared.")
                        conn.commit()
                        conn.close()
                        st.experimental_rerun()
