import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from pymongo import MongoClient
from bson import ObjectId

# MongoDB
db_name="finance_analyzer"
collection_name="expenses"
mongo_url="mongodb://localhost:27017/"

# Stores MongoDB data
def get_collection():
    try:
        client= MongoClient(mongo_url,serverSelectionTimeoutMS=2500)
        client.admin.command("ping")
        return client[db_name][collection_name]
    
    
    except Exception as exc:
        messagebox.showerror("MongoDB Error",f"Could not connect to MongoDB.\n{exc}")
        return None

collection=get_collection()

# Main Window
root=tk.Tk()
root.title("Personal Finance Analyzer")
root.geometry("1500x800")

# Variables
amount= tk.StringVar()
category= tk.StringVar(value="Food")
date= tk.StringVar(value=datetime.now().strftime("%d-%m-%Y"))
descript= tk.StringVar()
mode= tk.StringVar(value="Cash")
status= tk.StringVar(value="Ready")
select_id=None
chart=None

# Menu options
categories= ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Education", "Health", "Others"]
payment_modes= ["Cash", "UPI", "Card", "Net Banking", "Wallet", "Other"]

# Layout
header= ttk.Frame(root, padding=8)
header.pack(fill="x")
ttk.Label(header, text="Personal Finance Analyzer", font=("Segoe UI",16,"bold")).pack(side="left")
ttk.Label(header, textvariable=status).pack(side="right")

main= ttk.Frame(root,padding=10)
main.pack(fill="both",expand=True)
left= ttk.Frame(main)
left.pack(side="left",fill="y", padx=(0,10))
right= ttk.Frame(main)
right.pack(side="right",fill="both", expand=True)

# Input form
form= ttk.LabelFrame(left, text="Expense Entry", padding=10)
form.pack(fill="x")
fields= [("Amount",amount), ("Date (DD-MM-YYYY)",date), ("Description",descript)]

for r,(label,var) in enumerate(fields):
    ttk.Label(form, text=label).grid(row=r, column=0, sticky="w", pady=4, padx=(0,8))
    ttk.Entry(form, textvariable=var, width=26).grid(row=r, column=1, sticky="ew", pady=4)

form.grid_columnconfigure(1, weight=1)
ttk.Label(form, text="Category").grid(row=3, column=0, sticky="w", pady=4, padx=(0, 8))
ttk.Combobox(form, textvariable=category, values=categories, state="readonly", width=24).grid(row=3, column=1, sticky="ew", pady=4)
ttk.Label(form, text="Payment Mode").grid(row=4, column=0, sticky="w", pady=4, padx=(0, 8))
ttk.Combobox(form, textvariable=mode, values=payment_modes, state="readonly", width=24).grid(row=4, column=1, sticky="ew", pady=4)

# Records Table 
table_box= ttk.LabelFrame(right, text="Saved Expenses", padding=8)
table_box.pack(fill="both", expand=True)
cols= ("id", "category","amount",  "date", "description", "mode")
table= ttk.Treeview(table_box, columns=cols, show="headings", height=11)
for c in cols:
    table.heading(c, text=c.upper())
    table.column(c, width=150)
table.column("id", width=200)
table.pack(side="left", fill="both", expand=True)
scroll= ttk.Scrollbar(table_box, orient="vertical", command=table.yview)
table.configure(yscrollcommand=scroll.set)
scroll.pack(side="right", fill="y")

# Pie chart and Bar graph
chart_box= ttk.LabelFrame(right, text="Visualization", padding=8)
chart_box.pack(fill="both", expand=True, pady=(10,0))

# Form reset
def clear_form():
    global select_id  # modify selected record ID 
    amount.set("")
    category.set("Food")
    date.set(datetime.now().strftime("%d-%m-%Y"))
    descript.set("")
    mode.set("Cash")
    select_id=None
    table.selection_remove(table.selection())

# Removes previous chart
def clear_chart():
    global chart
    if chart:
        chart.get_tk_widget().destroy()
        chart=None

# Reads amount and date
def validate_form():
    amt= amount.get().strip()
    dt=date.get().strip()

    if not amt:  # Amount empty
        raise ValueError("Amount cannot be empty")

    amt=float(amt)
    if amt<=0:  # Amount valid check (positive) 
        raise ValueError("Amount must be greater than zero")

    # DAte format check
    dt= datetime.strptime(dt,"%d-%m-%Y").strftime("%d-%m-%Y")

    return {
        "amount": amount.get(),
        "category":category.get(),
        "date":dt,
        "description":descript.get().strip(),
        "mode":mode.get(),
    }

# Fetch records from database
def df_from_db():
    if collection is None:
        return pd.DataFrame()
    rows=[{
        "id": str(d["_id"]),
        "category": d.get("category","Others"),
        "amount": float(d.get("amount",0)),
        "date": d.get("date",""),
        "description": d.get("description","-"),
        "mode": d.get("mode","Other"),
    } for d in collection.find().sort("date",1)]  # Sort data in ascending date
    return pd.DataFrame(rows)

# Clear table before re-loading new data from database
def refresh_table():
    table.delete(*table.get_children()) # Unpacking operator (*) used to separetely pass each item of list 
    df=df_from_db()
    # data rows
    #  insertion to table
    for row in df.values:
        table.insert("","end", values=tuple(row))
    return df


# CRUD
def add_expense():
    if collection is None:
        messagebox.showwarning("Database", "MongoDB is not connected")
        return
    try:
        collection.insert_one(validate_form())
        status.set("Expense added")
        clear_form()
        refresh_table()
    except Exception as exc:
        messagebox.showerror("Input Error", str(exc))

# Fill form with values of selected row
def on_select(event=None):
    global select_id
    sel= table.selection()
    if not sel:
        return
    vals=table.item(sel[0])["values"]
    if not vals:
        return
    select_id=vals[0]
    amount.set(vals[1])
    category.set(vals[2])
    date.set(vals[3])
    descript.set(vals[4])
    mode.set(vals[5])

# Update values in selcted expense(row)
def update_expense():
    if collection is None:
        messagebox.showwarning("Database","MongoDB is not connected")
        return
    if not select_id:
        messagebox.showwarning("Select Expense","Select a row to update")
        return
    try:
        result= collection.update_one({"_id": ObjectId(select_id)}, {"$set": validate_form()})
        status.set("Updated" if result.modified_count else "No change")
        clear_form()
        refresh_table()
    except Exception as exc:
        messagebox.showerror("Update Error",str(exc))

# Remove selected record from datbase
def delete_expense():
    if collection is None:
        messagebox.showwarning("Database", "MongoDB is not connected")
        return
    if not select_id:
        messagebox.showwarning("Select Expense", "Select a row to delete")
        return
    if messagebox.askyesno("Confirm Delete", "Delete selected expense?"):
        collection.delete_one({"_id": ObjectId(select_id)})
        status.set("Deleted")
        clear_form()
        refresh_table()

# Mathematical Analysis
def show_summary():
    df= refresh_table()
    if df.empty:
        messagebox.showinfo("Summary","No data available")
        return
    total=df["amount"].sum()
    avg=df["amount"].mean()
    top=df.groupby("category")["amount"].sum().sort_values(ascending=False)
    messagebox.showinfo("Financial Summary", f"Total: inr.{total:.2f}\nAverage: inr.{avg:.2f}\nTop: {top.index[0]} (₹{top.iloc[0]:.2f})")
    status.set("Summary shown")


def show_pie_chart():
    data=refresh_table()

    if data.empty:
        messagebox.showinfo("Chart","No data available")
        return

    clear_chart()

    grouped= data.groupby("category")["amount"].sum()

    # create chart
    fig,ax= plt.subplots(figsize=(6,4))
    ax.pie(grouped.values, labels=grouped.index, autopct="%1.1f%%")
    ax.set_title("Category-wise Spending")
    ax.axis("equal")
    
    global chart
    chart= FigureCanvasTkAgg(fig, master=chart_box)
    chart.draw()
    chart.get_tk_widget().pack(fill="both", expand=True)
    status.set("Pie chart shown")

def show_monthly_trend():
    df= refresh_table()
    if df.empty:
        messagebox.showinfo("Chart","No data available")
        return
    temp=df.copy()
    temp["date"]= pd.to_datetime(temp["date"], errors="coerce")  # invalid date to missing value 
    temp= temp.dropna(subset=["date"])  # invalid date row removal
    if temp.empty:
        messagebox.showinfo("Chart", "Valid dates required")
        return
    clear_chart()
    temp["month"] = temp["date"].dt.to_period("M").astype(str)
    m = temp.groupby("month")["amount"].sum()
    fig,ax = plt.subplots(figsize=(6, 4))
    ax.bar(m.index, m.values)
    ax.set_title("Monthly Spending Trend")
    ax.set_xlabel("Month")
    ax.set_ylabel("Amount")
    fig.autofmt_xdate(rotation=30)  
    global chart
    chart= FigureCanvasTkAgg(fig, master=chart_box)
    chart.draw()
    chart.get_tk_widget().pack(fill="both", expand=True)
    status.set("Monthly trend shown")


def predict_next():
    df=refresh_table()
    if df.empty:
        messagebox.showinfo("Prediction", "No data available")
        return
    pred= float(np.mean(df["amount"].tail(5).to_numpy()))
    messagebox.showinfo("Prediction", f"Estimated next spending: inr.{pred:.2f}")
    status.set("Prediction shown")

# Buttons 
btns=ttk.Frame(left, padding=5)
btns.pack(fill="x", pady=(10, 0))
for text, cmd in [
    ("Add Expense",add_expense), ("Update Selected", update_expense), ("Delete Selected", delete_expense),("Show Summary", show_summary),
    ("Show Pie Chart", show_pie_chart), ("Show Monthly Trend", show_monthly_trend), ("Predict Next", predict_next), ("Refresh", refresh_table), ("Clear Form", clear_form),
]:
    ttk.Button(btns, text=text, command=cmd).pack(fill="x", pady=3)

refresh_table() # Load existing data on start

table.bind("<<TreeviewSelect>>", on_select) # Load data on selecting row

root.mainloop()  # Start program
