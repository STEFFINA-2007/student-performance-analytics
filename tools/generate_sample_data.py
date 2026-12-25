"""Create the synthetic sample dataset (fixed seed, so it is reproducible).

Run from the project root:  python tools/generate_sample_data.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

SUBJECTS = ["Mathematics", "Science", "English", "Computer Science", "Social Science"]
# Average difficulty of each subject (marks added to a student's ability).
SUBJECT_OFFSET = np.array([-5.0, -1.0, 2.0, 6.0, 0.0])

FIRST_NAMES = [
    "Aarav", "Aditi", "Akash", "Ananya", "Arjun", "Bhavana", "Charan", "Deepika", "Dinesh", "Divya",
    "Farhan", "Gayathri", "Harini", "Hari", "Ishaan", "Janani", "Karthik", "Kavya", "Keerthana", "Lokesh",
    "Madhumitha", "Manoj", "Meera", "Mohammed", "Nandhini", "Naveen", "Nikhil", "Pooja", "Pranav", "Priya",
    "Rahul", "Ramya", "Rithika", "Rohit", "Sanjay", "Shalini", "Sneha", "Surya", "Swetha", "Vignesh",
]
LAST_NAMES = [
    "Kumar", "Sharma", "Iyer", "Nair", "Reddy", "Menon", "Pillai", "Raj", "Krishnan", "Subramanian",
    "Gupta", "Joseph", "Rao", "Ali", "Balaji", "Verma",
]


def build_dataset(n_students: int = 120, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    all_names = [f"{first} {last}" for first in FIRST_NAMES for last in LAST_NAMES]
    names = rng.choice(all_names, size=n_students, replace=False)

    # One "ability" per student keeps their subject marks realistically related.
    ability = rng.normal(70, 13, size=n_students)
    noise = rng.normal(0, 7, size=(n_students, len(SUBJECTS)))
    marks = np.clip(np.rint(ability[:, None] + SUBJECT_OFFSET + noise), 18, 100)

    df = pd.DataFrame(marks, columns=SUBJECTS).astype("Int64")
    df.insert(0, "Student Name", names)
    df.insert(0, "Student ID", [f"STU{i:03d}" for i in range(1, n_students + 1)])

    # Blank out 14 marks, each in a different student's row.
    rows = rng.choice(n_students, size=14, replace=False)
    for row in rows:
        df.loc[row, SUBJECTS[rng.integers(len(SUBJECTS))]] = pd.NA

    # Append 6 exact copies of existing records, then shuffle them into the file.
    copies = df.iloc[rng.choice(n_students, size=6, replace=False)]
    df = pd.concat([df, copies], ignore_index=True)
    return df.sample(frac=1, random_state=seed).reset_index(drop=True)


if __name__ == "__main__":
    output = Path(__file__).resolve().parents[1] / "data" / "sample_students.csv"
    data = build_dataset()
    data.to_csv(output, index=False)
    print(f"Wrote {len(data)} rows to {output}")
