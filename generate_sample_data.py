"""Creates the sample dataset files used by main.py.

Run this once:  python3 generate_sample_data.py
It writes dataset/books.csv and dataset/transactions.csv.
The 50 books are real titles, but the borrowing records are SAMPLE
(randomly generated with a fixed seed) so the analysis has data to work with.
"""
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

random.seed(42)
DATASET_DIR = Path(__file__).parent / "dataset"
DATASET_DIR.mkdir(exist_ok=True)
AS_OF = date(2026, 11, 30)  # "today" for the sample data

BOOKS = [
    ("B001", "The Alchemist", "Paulo Coelho", "Fiction"),
    ("B002", "Wings of Fire", "A P J Abdul Kalam", "Biography"),
    ("B003", "A Brief History of Time", "Stephen Hawking", "Science"),
    ("B004", "The Discovery of India", "Jawaharlal Nehru", "History"),
    ("B005", "Python Crash Course", "Eric Matthes", "Programming"),
    ("B006", "Clean Code", "Robert C Martin", "Programming"),
    ("B007", "The Hobbit", "J R R Tolkien", "Fantasy"),
    ("B008", "1984", "George Orwell", "Fiction"),
    ("B009", "Sapiens", "Yuval Noah Harari", "History"),
    ("B010", "Cosmos", "Carl Sagan", "Science"),
    ("B011", "The Great Gatsby", "F Scott Fitzgerald", "Classic"),
    ("B012", "Pride and Prejudice", "Jane Austen", "Classic"),
    ("B013", "Atomic Habits", "James Clear", "Self Help"),
    ("B014", "Automate the Boring Stuff", "Al Sweigart", "Programming"),
    ("B015", "Fluent Python", "Luciano Ramalho", "Programming"),
    ("B016", "The Alchemy of Air", "Thomas Hager", "Science"),
    ("B017", "Introduction to Algorithms", "Thomas H Cormen", "Computer Science"),
    ("B018", "Operating System Concepts", "Abraham Silberschatz", "Computer Science"),
    ("B019", "Computer Networks", "Andrew S Tanenbaum", "Computer Science"),
    ("B020", "Database System Concepts", "Abraham Silberschatz", "Computer Science"),
    ("B021", "The 7 Habits of Highly Effective People", "Stephen R Covey", "Self Help"),
    ("B022", "Ikigai", "Hector Garcia", "Self Help"),
    ("B023", "Deep Work", "Cal Newport", "Self Help"),
    ("B024", "Think and Grow Rich", "Napoleon Hill", "Self Help"),
    ("B025", "To Kill a Mockingbird", "Harper Lee", "Classic"),
    ("B026", "Moby Dick", "Herman Melville", "Classic"),
    ("B027", "Jane Eyre", "Charlotte Bronte", "Classic"),
    ("B028", "The Pragmatic Programmer", "Andrew Hunt", "Programming"),
    ("B029", "The Kite Runner", "Khaled Hosseini", "Fiction"),
    ("B030", "Life of Pi", "Yann Martel", "Fiction"),
    ("B031", "The Book Thief", "Markus Zusak", "Fiction"),
    ("B032", "The Namesake", "Jhumpa Lahiri", "Fiction"),
    ("B033", "The White Tiger", "Aravind Adiga", "Fiction"),
    ("B034", "Harry Potter and the Philosopher's Stone", "J K Rowling", "Fantasy"),
    ("B035", "The Lion, the Witch and the Wardrobe", "C S Lewis", "Fantasy"),
    ("B036", "Steve Jobs", "Walter Isaacson", "Biography"),
    ("B037", "Long Walk to Freedom", "Nelson Mandela", "Biography"),
    ("B038", "A Short History of Nearly Everything", "Bill Bryson", "Science"),
    ("B039", "India After Gandhi", "Ramachandra Guha", "History"),
    ("B040", "Guns, Germs, and Steel", "Jared Diamond", "History"),
    ("B041", "And Then There Were None", "Agatha Christie", "Mystery"),
    ("B042", "The Hound of the Baskervilles", "Arthur Conan Doyle", "Mystery"),
    ("B043", "The Girl with the Dragon Tattoo", "Stieg Larsson", "Mystery"),
    ("B044", "Meditations", "Marcus Aurelius", "Philosophy"),
    ("B045", "The Republic", "Plato", "Philosophy"),
    ("B046", "Rich Dad Poor Dad", "Robert Kiyosaki", "Finance"),
    ("B047", "The Intelligent Investor", "Benjamin Graham", "Finance"),
    ("B048", "Me Before You", "Jojo Moyes", "Romance"),
    ("B049", "The Fault in Our Stars", "John Green", "Romance"),
    ("B050", "Gone Girl", "Gillian Flynn", "Thriller"),
]

FIRST = ["Aarav", "Diya", "Rohan", "Ananya", "Kabir", "Isha", "Vihaan", "Meera",
         "Arjun", "Saanvi", "Karan", "Priya", "Aditya", "Neha", "Rahul", "Sneha",
         "Yash", "Tanvi", "Manav", "Riya"]
LAST = ["Sharma", "Verma", "Yadav", "Singh", "Gupta", "Mehta", "Khanna", "Joshi"]

# 24 members with a few "heavy readers"
members = []
for i in range(24):
    members.append((f"M{i + 1:03d}", f"{FIRST[i % len(FIRST)]} {LAST[(i * 3) % len(LAST)]}"))
member_weights = [5 if i < 4 else 1 for i in range(24)]

# Programming / CS / Fiction / Self Help are more popular
cat_weight = {"Programming": 4, "Computer Science": 3, "Fiction": 3, "Self Help": 3,
              "Fantasy": 2, "Classic": 1.5, "Science": 1.5}
book_weights = [cat_weight.get(b[3], 1) for b in BOOKS]

transactions = []
start = date(2026, 1, 5)
tid = 1
for _ in range(320):
    book = random.choices(BOOKS, weights=book_weights)[0]
    member = random.choices(members, weights=member_weights)[0]
    issue = start + timedelta(days=random.randint(0, (AS_OF - start).days - 1))
    due = issue + timedelta(days=14)
    # most returns on time, ~25% late
    days_kept = random.randint(3, 14) if random.random() > 0.25 else random.randint(15, 30)
    ret = issue + timedelta(days=days_kept)
    transactions.append([tid, book[0], member[0], member[1], issue, due, ret])
    tid += 1

df = pd.DataFrame(transactions, columns=["transaction_id", "book_id", "member_id",
                                         "member_name", "issue_date", "due_date", "return_date"])
df = df.sort_values("issue_date").reset_index(drop=True)
df["transaction_id"] = range(1, len(df) + 1)

# Remove overlapping loans of the same book (a book can't be issued twice at once)
keep = []
last_return = {}
for _, row in df.iterrows():
    if row["book_id"] in last_return and row["issue_date"] <= last_return[row["book_id"]]:
        continue
    last_return[row["book_id"]] = row["return_date"]
    keep.append(row)
df = pd.DataFrame(keep).reset_index(drop=True)

# Make 8 recent loans "still issued" (no return date yet): 5 within the loan
# period and 3 already overdue, each on a different book.
current_books = set()
quota = {"recent": 5, "overdue": 3}
for idx in reversed(df.index):
    row = df.loc[idx]
    age = (AS_OF - row["issue_date"]).days
    kind = "recent" if age <= 13 else ("overdue" if 16 <= age <= 35 else None)
    if kind and quota[kind] > 0 and row["book_id"] not in current_books:
        df.loc[idx, "return_date"] = pd.NaT
        current_books.add(row["book_id"])
        quota[kind] -= 1
    if not any(quota.values()):
        break

# A returned loan can't extend past the report date
df.loc[df["return_date"].notna() & (df["return_date"] > AS_OF), "return_date"] = AS_OF
df["transaction_id"] = range(1, len(df) + 1)

# Build books.csv status columns from the open loans
books_df = pd.DataFrame(BOOKS, columns=["book_id", "title", "author", "category"])
books_df["status"] = "Available"
books_df["issued_to"] = ""
for _, row in df[df["return_date"].isna()].iterrows():
    mask = books_df["book_id"] == row["book_id"]
    books_df.loc[mask, "status"] = "Issued"
    books_df.loc[mask, "issued_to"] = row["member_name"]

books_df.to_csv(DATASET_DIR / "books.csv", index=False, encoding="utf-8")
df.to_csv(DATASET_DIR / "transactions.csv", index=False, encoding="utf-8")
print(f"books.csv: {len(books_df)} books | transactions.csv: {len(df)} records")
print("Currently issued:", (books_df['status'] == 'Issued').sum())
