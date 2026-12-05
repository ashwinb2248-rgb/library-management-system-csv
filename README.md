# Library Management System with Data Analysis & Member Cards

## Project overview
A beginner-friendly Python project that manages a small library's book catalogue and analyses its borrowing records. It extends a basic CSV library system (add, search, issue, return, delete) with **pandas** analysis, **four charts**, and **member library cards**.

## Features
- Reads the book catalogue and borrowing records from CSV files using pandas.
- Add, search, issue, return and delete books. Every change is saved straight back to the CSV files.
- Blocks double-issuing, returning an available book, and deleting a book that is currently issued.
- Calculates days kept, days overdue, fines and loan status for every transaction.
- Shows an overview: totals, top 10 most borrowed books, borrowing by category and books overdue right now.
- Creates four graphs.
- Exports analysis CSV files and member library cards.

## Dataset
The project uses two files in the `dataset/` folder:

| File | Contents |
|---|---|
| `books.csv` | 50 books across 14 categories: `book_id, title, author, category, status, issued_to` |
| `transactions.csv` | 249 borrowing records: `transaction_id, book_id, member_id, member_name, issue_date, due_date, return_date` |

**Important:** the 50 book titles are real, but the borrowing records and member names are **randomly generated sample data** (fixed seed), created by `generate_sample_data.py`. They are not real library or student records. Replace `transactions.csv` with your own records (same columns) to analyse real data.

## Library rules used in this project
| Rule | Value |
|---|---|
| Loan period | 14 days from the issue date |
| Fine | Rs. 2 per day after the due date |
| Member standing | **Has Overdue Books** if any book is overdue and not returned, otherwise **Good Standing** |
| Analysis date | `AS_OF_DATE = "2026-11-30"` in `main.py` (set to `None` to use today's date) |

These are sample project rules, not an official library policy.

## Requirements
- Python 3
- pandas, numpy, matplotlib, seaborn

## Run the project
```bash
python3 -m pip install -r requirements.txt
python3 main.py
```
Optional: `python3 generate_sample_data.py` recreates the sample dataset. `python3 main.py --auto` creates every output file without using the menu.

If your system blocks a global install, use a virtual environment:
```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
python3 -m pip install -r requirements.txt
python3 main.py
```

## Main menu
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
12. Exit

## Output files (created in `output/`)
- `book_analysis.csv`: per book, times borrowed, average days kept, fines, status
- `category_summary.csv`: per category, books, borrowings, borrows per book
- `all_member_report_cards.csv`: one row per member
- `category_borrowings.png`, `monthly_borrowings.png`, `top_books.png`, `loan_status.png`
- `M001_library_card.txt`: sample member card (option 11 creates one for any member ID)

## Project structure
```
main.py                    menu, analysis, graphs, cards
generate_sample_data.py    creates the sample dataset
requirements.txt
dataset/books.csv
dataset/transactions.csv
output/                    generated files
```

## Important note
Borrowing patterns here are descriptive and come from sample data, so they show how the analysis works, not how real readers behave.
