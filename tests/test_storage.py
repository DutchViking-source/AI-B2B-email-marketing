import sqlite3

from combat_leads.models import Lead
from combat_leads.storage import LeadStore


def make_store(tmp_path):
    return LeadStore(str(tmp_path / "leads.db"))


def test_migrates_old_schema_missing_step4_column(tmp_path):
    db_path = str(tmp_path / "old.db")
    # Simulate a leads.db created before step4_sent_at existed.
    conn = sqlite3.connect(db_path)
    conn.execute("""
        CREATE TABLE leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            gym_name TEXT NOT NULL,
            niche TEXT NOT NULL,
            city TEXT, state TEXT, country TEXT, address TEXT, phone TEXT,
            website TEXT, email TEXT, email_source TEXT, place_id TEXT,
            status TEXT NOT NULL DEFAULT 'new',
            step1_sent_at TEXT, step2_sent_at TEXT, step3_sent_at TEXT,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

    store = LeadStore(db_path)  # should migrate, not raise
    lead = Lead(gym_name="Old Schema Gym", niche="mma", place_id="p-old")
    row_id, created = store.upsert_lead(lead)
    assert created is True
    assert store.get_by_id(row_id).step4_sent_at is None


def test_insert_and_count(tmp_path):
    store = make_store(tmp_path)
    lead = Lead(gym_name="Gracie Barra Test", niche="bjj", website="https://gb-test.com", place_id="p1")
    row_id, created = store.upsert_lead(lead)
    assert created is True
    assert store.counts_by_status() == {"new": 1}
    fetched = store.get_by_id(row_id)
    assert fetched.gym_name == "Gracie Barra Test"


def test_dedup_by_place_id(tmp_path):
    store = make_store(tmp_path)
    lead1 = Lead(gym_name="Gym A", niche="mma", website="", place_id="dup1")
    lead2 = Lead(gym_name="Gym A", niche="mma", website="https://gyma.com", email="a@gyma.com", place_id="dup1")
    id1, created1 = store.upsert_lead(lead1)
    id2, created2 = store.upsert_lead(lead2)
    assert created1 is True
    assert created2 is False
    assert id1 == id2
    fetched = store.get_by_id(id1)
    assert fetched.website == "https://gyma.com"
    assert fetched.email == "a@gyma.com"


def test_update_status(tmp_path):
    store = make_store(tmp_path)
    lead = Lead(gym_name="Gym B", niche="boxing", email="b@gymb.com", place_id="p2")
    row_id, _ = store.upsert_lead(lead)
    store.update_status(row_id, "emailed_step1", "step1_sent_at")
    fetched = store.get_by_id(row_id)
    assert fetched.status == "emailed_step1"
    assert fetched.step1_sent_at is not None


def test_export_csv(tmp_path):
    store = make_store(tmp_path)
    store.upsert_lead(Lead(gym_name="Gym C", niche="muay_thai", place_id="p3"))
    out_path = tmp_path / "out.csv"
    n = store.export_csv(str(out_path))
    assert n == 1
    assert out_path.exists()
    content = out_path.read_text()
    assert "Gym C" in content


def test_export_csv_respects_limit(tmp_path):
    store = make_store(tmp_path)
    for i in range(5):
        store.upsert_lead(Lead(gym_name=f"Gym {i}", niche="mma", place_id=f"p{i}"))
    out_path = tmp_path / "out.csv"
    n = store.export_csv(str(out_path), limit=3)
    assert n == 3
    lines = out_path.read_text().strip().splitlines()
    assert len(lines) == 4  # header + 3 rows


def test_next_unsearched_cities_skips_marked_ones(tmp_path):
    store = make_store(tmp_path)
    master = ["Miami, FL", "Austin, TX", "Denver, CO", "Seattle, WA"]
    store.mark_city_searched("Miami, FL")
    store.mark_city_searched("Austin, TX")

    next_cities = store.next_unsearched_cities(master, count=2)
    assert next_cities == ["Denver, CO", "Seattle, WA"]


def test_next_unsearched_cities_empty_when_exhausted(tmp_path):
    store = make_store(tmp_path)
    master = ["Miami, FL", "Austin, TX"]
    for city in master:
        store.mark_city_searched(city)
    assert store.next_unsearched_cities(master, count=5) == []


def test_mark_city_searched_is_idempotent(tmp_path):
    store = make_store(tmp_path)
    store.mark_city_searched("Miami, FL")
    store.mark_city_searched("Miami, FL")
    assert store.searched_cities() == {"Miami, FL"}
