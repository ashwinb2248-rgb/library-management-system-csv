"""Library Management System with Data Analysis and Member Report Cards.

A beginner-friendly, menu-driven project built with pandas, NumPy,
Matplotlib and Seaborn. It manages a book catalogue (add, search, issue,
return, delete) and analyses borrowing records (popular categories, monthly
trends, overdue loans, fines and member report cards).

Run:   python3 main.py          (interactive menu)
       python3 main.py --auto   (create all output files without the menu)
"""
import sys
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # save charts to files without opening windows
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

# ----------------------------- Settings -----------------------------
BASE_DIR = Path(__file__).parent
DATASET_DIR = BASE_DIR / "dataset"
OUTPUT_DIR = BASE_DIR / "output"
BOOKS_FILE = DATASET_DIR / "books.csv"
TRANSACTIONS_FILE = DATASET_DIR / "transactions.csv"

BOOK_COLUMNS = ["book_id", "title", "author", "category", "status", "issued_to"]
TRANSACTION_COLUMNS = ["transaction_id", "book_id", "member_id", "member_name",
                       "issue_date", "due_date", "return_date"]
LOAN_DAYS = 14          # books are due 14 days after issue
FINE_PER_DAY = 2        # Rs. 2 per overdue day (sample project rule)
# The date used to judge overdue loans. Sample data ends on 30 Nov 2026,
# so analysis is reproducible. Set to None to use today's real date.
AS_OF_DATE = "2026-11-30"

sns.set_theme(style="whitegrid")


# ----------------------------- Loading -----------------------------
def today():
    """Date used for new transactions and overdue checks."""
    return pd.Timestamp(AS_OF_DATE) if AS_OF_DATE else pd.Timestamp(date.today())


def load_books():
    """Read books.csv; create an empty file with headers if it is missing."""
    DATASET_DIR.mkdir(exist_ok=True)
    if not BOOKS_FILE.exists():
        pd.DataFrame(columns=BOOK_COLUMNS).to_csv(BOOKS_FILE, index=False, encoding="utf-8")
    books = pd.read_csv(BOOKS_FILE, dtype=str, keep_default_na=False)
    missing = [c for c in BOOK_COLUMNS if c not in books.columns]
    if missing:
        sys.exit(f"books.csv is missing columns: {', '.join(missing)}")
    return books[BOOK_COLUMNS]


def load_transactions():
    """Read transactions.csv and convert the date columns."""
    if not TRANSACTIONS_FILE.exists():
        pd.DataFrame(columns=TRANSACTION_COLUMNS).to_csv(TRANSACTIONS_FILE, index=False, encoding="utf-8")
    tx = pd.read_csv(TRANSACTIONS_FILE)
    missing = [c for c in TRANSACTION_COLUMNS if c not in tx.columns]
    if missing:
        sys.exit(f"transactions.csv is missing columns: {', '.join(missing)}")
    for col in ["issue_date", "due_date", "return_date"]:
        tx[col] = pd.to_datetime(tx[col], errors="coerce")
    return tx


def save_books(books):
    books.to_csv(BOOKS_FILE, index=False, encoding="utf-8")


def save_transactions(tx):
    out = tx.copy()
    for col in ["issue_date", "due_date", "return_date"]:
        out[col] = out[col].dt.strftime("%Y-%m-%d")
    out.to_csv(TRANSACTIONS_FILE, index=False, encoding="utf-8")


# ----------------------------- Calculations -----------------------------
def add_loan_fields(tx):
    """Add days_kept, days_overdue, fine and loan_status to each transaction."""
    tx = tx.copy()
    end_date = tx["return_date"].fillna(today())            # open loans run until "today"
    tx["days_kept"] = (end_date - tx["issue_date"]).dt.days
    tx["days_overdue"] = np.maximum((end_date - tx["due_date"]).dt.days, 0)
    tx["fine"] = tx["days_overdue"] * FINE_PER_DAY
    tx["loan_status"] = np.select(
        [tx["return_date"].isna() & (tx["days_overdue"] > 0),
         tx["return_date"].isna(),
         tx["days_overdue"] > 0],
        ["Overdue (not returned)", "Issued", "Returned late"],
        default="Returned on time",
    )
    return tx


def build_book_analysis(books, tx):
    """One row per book: times borrowed, average days kept, current status."""
    stats = (tx.groupby("book_id")
               .agg(times_borrowed=("transaction_id", "count"),
                    avg_days_kept=("days_kept", "mean"),
                    total_fines=("fine", "sum"))
               .reset_index())
    result = books.merge(stats, on="book_id", how="left")
    result["times_borrowed"] = result["times_borrowed"].fillna(0).astype(int)
    result["avg_days_kept"] = result["avg_days_kept"].round(1)
    result["total_fines"] = result["total_fines"].fillna(0).astype(int)
    return result


def build_category_summary(book_analysis):
    summary = (book_analysis.groupby("category")
               .agg(books=("book_id", "count"),
                    times_borrowed=("times_borrowed", "sum"),
                    currently_issued=("status", lambda s: (s == "Issued").sum()))
               .reset_index())
    summary["borrows_per_book"] = (summary["times_borrowed"] / summary["books"]).round(2)
    return summary.sort_values("times_borrowed", ascending=False).reset_index(drop=True)


def member_standing(row):
    if row["currently_overdue"] > 0:
        return "Has Overdue Books"
    return "Good Standing"


def build_member_cards(tx, books):
    """One report card row per member."""
    tx = tx.merge(books[["book_id", "category"]], on="book_id", how="left")
    rows = []
    for (member_id, name), g in tx.groupby(["member_id", "member_name"]):
        fav = g["category"].mode()
        rows.append({
            "member_id": member_id,
            "member_name": name,
            "books_borrowed": len(g),
            "books_returned": int(g["return_date"].notna().sum()),
            "currently_holding": int(g["return_date"].isna().sum()),
            "late_returns": int((g["loan_status"] == "Returned late").sum()),
            "currently_overdue": int((g["loan_status"] == "Overdue (not returned)").sum()),
            "total_fines": int(g["fine"].sum()),
            "favourite_category": fav.iloc[0] if len(fav) else "-",
        })
    cards = pd.DataFrame(rows)
    cards["standing"] = cards.apply(member_standing, axis=1)
    return cards.sort_values("books_borrowed", ascending=False).reset_index(drop=True)


# ----------------------------- Catalogue operations -----------------------------
def show_table(df, columns, widths):
    header = "".join(f"{c.upper():<{w}}" for c, w in zip(columns, widths))
    print("\n" + header)
    print("-" * sum(widths))
    for _, row in df.iterrows():
        print("".join(f"{str(row[c])[:w - 1]:<{w}}" for c, w in zip(columns, widths)))
    print("-" * sum(widths))
    print(f"{len(df)} record(s)")


def display_books(books):
    if books.empty:
        print("No book records found.")
        return
    show_table(books, ["book_id", "title", "author", "category", "status", "issued_to"],
               [8, 34, 24, 18, 11, 18])


def search_book(books):
    term = input("Enter book ID or title to search: ").strip().lower()
    if not term:
        print("Search text cannot be empty.")
        return
    mask = (books["book_id"].str.lower().str.contains(term, regex=False)
            | books["title"].str.lower().str.contains(term, regex=False))
    if books[mask].empty:
        print("No book records found.")
    else:
        display_books(books[mask])


def add_book(books):
    book_id = input("Enter book ID: ").strip().upper()
    if (books["book_id"].str.upper() == book_id).any():
        print("This book ID already exists.")
        return books
    title = input("Enter book title: ").strip()
    author = input("Enter author name: ").strip()
    category = input("Enter category: ").strip()
    if not all([book_id, title, author, category]):
        print("All fields are required.")
        return books
    new_row = pd.DataFrame([{"book_id": book_id, "title": title, "author": author,
                             "category": category, "status": "Available", "issued_to": ""}])
    books = pd.concat([books, new_row], ignore_index=True)
    save_books(books)
    print("Book added successfully.")
    return books


def issue_book(books, tx):
    book_id = input("Enter book ID to issue: ").strip().upper()
    match = books["book_id"].str.upper() == book_id
    if not match.any():
        print("Book ID not found.")
        return books, tx
    idx = books[match].index[0]
    if books.at[idx, "status"] == "Issued":
        print("This book is already issued.")
        return books, tx
    member_id = input("Enter member ID (e.g. M001): ").strip().upper()
    name = input("Enter member name: ").strip()
    if not member_id or not name:
        print("Member ID and name cannot be empty.")
        return books, tx
    issue_date = today()
    new_tx = pd.DataFrame([{
        "transaction_id": int(tx["transaction_id"].max() + 1) if len(tx) else 1,
        "book_id": books.at[idx, "book_id"], "member_id": member_id, "member_name": name,
        "issue_date": issue_date, "due_date": issue_date + pd.Timedelta(days=LOAN_DAYS),
        "return_date": pd.NaT}])
    tx = pd.concat([tx, new_tx], ignore_index=True)
    books.at[idx, "status"] = "Issued"
    books.at[idx, "issued_to"] = name
    save_books(books)
    save_transactions(tx)
    print(f"Book issued successfully to {name}. Due date: "
          f"{(issue_date + pd.Timedelta(days=LOAN_DAYS)).date()}")
    return books, tx


def return_book(books, tx):
    book_id = input("Enter book ID to return: ").strip().upper()
    match = books["book_id"].str.upper() == book_id
    if not match.any():
        print("Book ID not found.")
        return books, tx
    idx = books[match].index[0]
    if books.at[idx, "status"] != "Issued":
        print("This book is already available.")
        return books, tx
    open_loan = tx[(tx["book_id"].str.upper() == book_id) & tx["return_date"].isna()]
    tx_idx = open_loan.index[-1]
    tx.at[tx_idx, "return_date"] = today()
    overdue_days = max((today() - tx.at[tx_idx, "due_date"]).days, 0)
    books.at[idx, "status"] = "Available"
    books.at[idx, "issued_to"] = ""
    save_books(books)
    save_transactions(tx)
    print("Book returned successfully.")
    if overdue_days:
        print(f"Late by {overdue_days} day(s). Fine: Rs. {overdue_days * FINE_PER_DAY}")
    return books, tx


def delete_book(books):
    book_id = input("Enter book ID to delete: ").strip().upper()
    match = books["book_id"].str.upper() == book_id
    if not match.any():
        print("Book ID not found.")
        return books
    if books.loc[match, "status"].iloc[0] == "Issued":
        print("Return this book before deleting its record.")
        return books
    books = books[~match].reset_index(drop=True)
    save_books(books)
    print("Book record deleted.")
    return books


# ----------------------------- Analysis display -----------------------------
def show_overview(books, tx):
    ba = build_book_analysis(books, tx)
    cat = build_category_summary(ba)
    total = len(books)
    issued = int((books["status"] == "Issued").sum())
    overdue = tx[tx["loan_status"] == "Overdue (not returned)"]
    print("\n===== LIBRARY OVERVIEW =====")
    print(f"As-of date            : {today().date()}")
    print(f"Total books           : {total}")
    print(f"Available             : {total - issued}")
    print(f"Currently issued      : {issued}")
    print(f"Categories            : {books['category'].nunique()}")
    print(f"Total transactions    : {len(tx)}")
    print(f"Returned late         : {(tx['loan_status'] == 'Returned late').sum()}")
    print(f"Overdue (not returned): {len(overdue)}")
    print(f"Total fines (Rs.)     : {int(tx['fine'].sum())}")
    print(f"Average days kept     : {tx['days_kept'].mean():.1f}")

    print("\n--- Top 10 most borrowed books ---")
    top = ba.sort_values("times_borrowed", ascending=False).head(10)
    show_table(top, ["book_id", "title", "category", "times_borrowed"], [8, 38, 18, 15])

    print("\n--- Borrowing by category ---")
    show_table(cat, ["category", "books", "times_borrowed", "borrows_per_book"], [20, 8, 16, 18])

    if not overdue.empty:
        print("\n--- Books overdue right now ---")
        show_table(overdue.merge(books[["book_id", "title"]], on="book_id"),
                   ["book_id", "title", "member_name", "days_overdue", "fine"], [8, 34, 18, 14, 6])


def save_analysis_files(books, tx):
    OUTPUT_DIR.mkdir(exist_ok=True)
    ba = build_book_analysis(books, tx)
    cat = build_category_summary(ba)
    cards = build_member_cards(tx, books)
    ba.to_csv(OUTPUT_DIR / "book_analysis.csv", index=False)
    cat.to_csv(OUTPUT_DIR / "category_summary.csv", index=False)
    cards.to_csv(OUTPUT_DIR / "all_member_report_cards.csv", index=False)
    print("Saved book_analysis.csv, category_summary.csv and all_member_report_cards.csv in output/")


# ----------------------------- Graphs -----------------------------
def create_graphs(books, tx):
    OUTPUT_DIR.mkdir(exist_ok=True)
    ba = build_book_analysis(books, tx)
    cat = build_category_summary(ba)

    # 1. Books borrowed by category
    plt.figure(figsize=(10, 6))
    sns.barplot(data=cat, x="times_borrowed", y="category", color="#4C72B0")
    plt.title("Times Borrowed by Category")
    plt.xlabel("Number of Borrowings")
    plt.ylabel("Category")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "category_borrowings.png", dpi=150)
    plt.close()

    # 2. Borrowings per month
    monthly = tx.groupby(tx["issue_date"].dt.to_period("M")).size()
    plt.figure(figsize=(9, 5))
    sns.barplot(x=[p.strftime("%b") for p in monthly.index], y=monthly.values, color="#4C72B0")
    plt.title("Books Issued per Month")
    plt.xlabel("Month")
    plt.ylabel("Number of Books Issued")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "monthly_borrowings.png", dpi=150)
    plt.close()

    # 3. Top 10 books
    top = ba.sort_values("times_borrowed", ascending=False).head(10)
    plt.figure(figsize=(10, 6))
    sns.barplot(data=top, x="times_borrowed", y="title", color="#4C72B0")
    plt.title("Top 10 Most Borrowed Books")
    plt.xlabel("Number of Borrowings")
    plt.ylabel("Book Title")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "top_books.png", dpi=150)
    plt.close()

    # 4. Loan status
    order = ["Returned on time", "Returned late", "Issued", "Overdue (not returned)"]
    counts = tx["loan_status"].value_counts().reindex(order).fillna(0)
    plt.figure(figsize=(9, 5))
    sns.barplot(x=counts.index, y=counts.values, color="#4C72B0")
    plt.title("Loan Status of All Transactions")
    plt.xlabel("Loan Status")
    plt.ylabel("Number of Transactions")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "loan_status.png", dpi=150)
    plt.close()
    print("Saved 4 graphs in output/: category_borrowings.png, monthly_borrowings.png, "
          "top_books.png, loan_status.png")


# ----------------------------- Report cards -----------------------------
def card_text(row):
    line = "=" * 40
    return (
        f"\n{line}\n           MEMBER LIBRARY CARD\n{line}\n"
        f"Member ID           : {row['member_id']}\n"
        f"Member Name         : {row['member_name']}\n\n"
        f"{'ACTIVITY':<22}{'COUNT':>10}\n{'-' * 40}\n"
        f"{'Books borrowed':<22}{row['books_borrowed']:>10}\n"
        f"{'Books returned':<22}{row['books_returned']:>10}\n"
        f"{'Currently holding':<22}{row['currently_holding']:>10}\n"
        f"{'Late returns':<22}{row['late_returns']:>10}\n"
        f"{'Currently overdue':<22}{row['currently_overdue']:>10}\n{'-' * 40}\n"
        f"Total fines         : Rs. {row['total_fines']}\n"
        f"Favourite category  : {row['favourite_category']}\n"
        f"Standing            : {row['standing']}\n{line}\n"
        "Note: This is an automatically generated\nlibrary activity report.\n"
    )


def generate_all_cards(books, tx):
    OUTPUT_DIR.mkdir(exist_ok=True)
    build_member_cards(tx, books).to_csv(OUTPUT_DIR / "all_member_report_cards.csv", index=False)
    print("Saved all_member_report_cards.csv in output/")


def generate_one_card(books, tx, member_id=None):
    cards = build_member_cards(tx, books)
    if member_id is None:
        member_id = input("Enter member ID (e.g. M001): ").strip().upper()
    match = cards[cards["member_id"].str.upper() == member_id.upper()]
    if match.empty:
        print("Member ID not found.")
        return
    row = match.iloc[0]
    OUTPUT_DIR.mkdir(exist_ok=True)
    path = OUTPUT_DIR / f"{row['member_id']}_library_card.txt"
    path.write_text(card_text(row), encoding="utf-8")
    print(card_text(row))
    print(f"Saved {path.name} in output/")


# ----------------------------- Menu -----------------------------
MENU = """
========== LIBRARY MANAGEMENT SYSTEM ==========
 1. Display all books
 2. Add a new book
 3. Search for a book
 4. Issue a book
 5. Return a book
 6. Delete a book record
 7. View library analysis
 8. Save analysis files
 9. Create graphs
10. Generate member cards for all members
11. Generate one member's card
12. Exit"""


def main():
    books = load_books()
    tx = add_loan_fields(load_transactions())

    if "--auto" in sys.argv:
        show_overview(books, tx)
        save_analysis_files(books, tx)
        create_graphs(books, tx)
        generate_all_cards(books, tx)
        generate_one_card(books, tx, "M001")
        return

    while True:
        print(MENU)
        choice = input("Enter your choice (1-12): ").strip()
        if choice == "1":
            display_books(books)
        elif choice == "2":
            books = add_book(books)
        elif choice == "3":
            search_book(books)
        elif choice == "4":
            books, raw = issue_book(books, load_transactions())
            tx = add_loan_fields(raw)
        elif choice == "5":
            books, raw = return_book(books, load_transactions())
            tx = add_loan_fields(raw)
        elif choice == "6":
            books = delete_book(books)
        elif choice == "7":
            show_overview(books, tx)
        elif choice == "8":
            save_analysis_files(books, tx)
        elif choice == "9":
            create_graphs(books, tx)
        elif choice == "10":
            generate_all_cards(books, tx)
        elif choice == "11":
            generate_one_card(books, tx)
        elif choice == "12":
            print("Goodbye!")
            break
        else:
            print("Invalid choice. Please enter a number from 1 to 12.")


if __name__ == "__main__":
    main()
