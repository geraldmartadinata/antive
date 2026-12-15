"""Editable fictional starting profiles. The values match research/pilot.md."""

from datetime import date

from .budget import Budget, Expense, Goal, Income, Obligation

START = date(2027, 1, 11)


def young_worker() -> Budget:
    return Budget(
        today=START,
        balance=1_700_000,
        flex_limit=950_000,
        income=Income("Gaji", 2_700_000, date(2027, 1, 15), "monthly"),
        obligations=[
            Obligation("kos", "Uang kos", 800_000, date(2027, 1, 14), "monthly", "bill"),
            Obligation("dana-darurat", "Setoran dana darurat", 300_000, date(2027, 1, 14), "monthly", "saving"),
        ],
        goal=Goal("Dana darurat", 1_800_000, 3_000_000),
        expenses=[Expense("awal", date(2027, 1, 10), "Belanja fleksibel tercatat", 250_000, "flexible")],
    )


def student() -> Budget:
    return Budget(
        today=START,
        balance=410_000,
        flex_limit=300_000,
        income=Income("Uang saku", 350_000, date(2027, 1, 15), "weekly"),
        obligations=[
            Obligation("praktikum", "Iuran praktikum", 125_000, date(2027, 1, 13), "once", "bill"),
            Obligation("dana-darurat", "Setoran dana darurat", 40_000, date(2027, 1, 14), "weekly", "saving"),
        ],
        goal=Goal("Dana darurat", 160_000, 400_000),
        expenses=[Expense("awal", date(2027, 1, 10), "Belanja fleksibel tercatat", 40_000, "flexible")],
    )


TEMPLATES = {
    "pekerja": ("Pekerja muda", young_worker),
    "mahasiswa": ("Mahasiswa", student),
}
