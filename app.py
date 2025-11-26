import streamlit as st
import pandas as pd
import qrcode
from PIL import Image
import matplotlib.pyplot as plt
from datetime import datetime
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
import os

# ---------------------------------------
# INITIAL SETUP
# ---------------------------------------
#Hellos

st.set_page_config(page_title="YOLO Parking System", layout="wide")

parking_slots = {
    "A1": "Available", "A2": "Occupied", "A3": "Available",
    "B1": "Available", "B2": "Available", "B3": "Occupied",
    "C1": "Available", "C2": "Available", "C3": "Available"
}

vehicles = ["Two Wheeler", "Three Wheeler", "Four Wheeler", "Other"]

LOG_FILE = "parking_logs.csv"
LOGO_PATH = "logo.png"  # optional logo

# ---------------------------------------
# Save Booking Log
# ---------------------------------------
def save_log(data):
    df = pd.DataFrame([data])
    try:
        if not os.path.exists(LOG_FILE):
            df.to_csv(LOG_FILE, index=False)
        else:
            df_existing = pd.read_csv(LOG_FILE)
            df_total = pd.concat([df_existing, df], ignore_index=True)
            df_total.to_csv(LOG_FILE, index=False)
    except Exception as e:
        st.error(f"Error saving log: {e}")

# ---------------------------------------
# Generate QR Code
# ---------------------------------------
def generate_qr(info, filename):
    try:
        qr = qrcode.make(info)
        qr.save(filename)
        return True
    except Exception as e:
        st.error(f"QR Generation Error: {e}")
        return False

# ---------------------------------------
# Generate PDF Receipt
# ---------------------------------------
def generate_pdf(data, pdf_filename):
    try:
        c = canvas.Canvas(pdf_filename, pagesize=A4)
        width, height = A4

        # Add logo if exists
        if os.path.exists(LOGO_PATH):
            try:
                c.drawImage(LOGO_PATH, 200, height - 150, width=180, preserveAspectRatio=True)
            except Exception:
                pass

        y = height - 200
        c.setFont("Helvetica-Bold", 18)
        c.drawString(150, y, "YOLO PARKING RECEIPT")

        y -= 40
        c.setFont("Helvetica", 12)

        for label, value in data.items():
            c.drawString(50, y, f"{label}: {value}")
            y -= 22

        c.save()
        return True

    except Exception as e:
        st.error(f"PDF Generation Error: {e}")
        return False

# ---------------------------------------
# Show Parking Map
# ---------------------------------------
def display_parking_map(parking):
    st.subheader("🅿 Live Parking Map")

    floors = sorted(set(k[0] for k in parking.keys()))
    for floor in floors:
        st.markdown(f"### Floor {floor}")

        row_slots = sorted([slot for slot in parking if slot.startswith(floor)],
                           key=lambda x: int(x[1:]))

        cols = st.columns(len(row_slots))
        for i, slot in enumerate(row_slots):
            status = parking[slot]
            color = "🟩" if status == "Available" else "🟥"
            cols[i].markdown(f"**{slot}: {color}**")

# ---------------------------------------
# Occupancy Chart
# ---------------------------------------
def occupancy_chart(parking):
    try:
        labels = ["Available", "Occupied"]
        values = [
            list(parking.values()).count("Available"),
            list(parking.values()).count("Occupied")
        ]

        fig, ax = plt.subplots()
        ax.bar(labels, values)
        ax.set_title("Parking Occupancy Status")

        st.pyplot(fig)
    except Exception as e:
        st.error(f"Chart Error: {e}")

# ---------------------------------------
# STREAMLIT UI
# ---------------------------------------

st.title("🚗 YOLO SMART PARKING SYSTEM")
st.markdown("---")

col1, col2 = st.columns(2)

with col1:
    display_parking_map(parking_slots)

with col2:
    occupancy_chart(parking_slots)

# ---------------------------------------
# Booking Section
# ---------------------------------------
st.header("📌 Book Your Parking Slot")

vehicle_type = st.selectbox("Select Vehicle Type", vehicles)
if vehicle_type == "Other":
    vehicle_type = st.text_input("Enter Vehicle Type")

vehicle_number = st.text_input("Enter Vehicle Number (e.g., MH1234)").upper().strip()
hours = st.number_input("How many hours do you want to park?", min_value=1.0, step=0.5)

available_slots = [slot for slot, status in parking_slots.items() if status == "Available"]
selected_slot = st.selectbox("Choose Parking Slot", available_slots)

if st.button("Confirm Booking"):
    if vehicle_number == "":
        st.error("Please enter a valid vehicle number.")
    else:
        entry_time = datetime.now()
        rate_per_hour = 30
        total_pay = rate_per_hour * float(hours)

        st.success(f"Payment Successful! Total ₹{total_pay}")

        parking_slots[selected_slot] = "Occupied"

        # Generate QR
        qr_filename = f"qr_{vehicle_number}.png"
        qr_data = f"{vehicle_number} | Slot: {selected_slot} | Time: {entry_time}"
        if generate_qr(qr_data, qr_filename):
            st.image(qr_filename, caption="Your QR Code")

        # Generate PDF
        pdf_filename = f"receipt_{vehicle_number}.pdf"
        pdf_data = {
            "Vehicle": vehicle_type,
            "Vehicle No": vehicle_number,
            "Parking Slot": selected_slot,
            "Entry Time": entry_time.strftime("%Y-%m-%d %H:%M:%S"),
            "Booked Hours": hours,
            "Total Payment": f"₹{total_pay}"
        }

        if generate_pdf(pdf_data, pdf_filename):
            with open(pdf_filename, "rb") as f:
                st.download_button("Download Receipt PDF", f, file_name=pdf_filename)

        # Save log
        save_log({
            "vehicle_no": vehicle_number,
            "vehicle_type": vehicle_type,
            "slot": selected_slot,
            "entry_time": entry_time.strftime("%Y-%m-%d %H:%M:%S"),
            "booked_hours": hours,
            "payment": total_pay
        })

        st.balloons()
