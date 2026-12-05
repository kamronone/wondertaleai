-- Manual PostgreSQL migration. Dedicated isolated WonderTale database only.
-- Requires 001_private_foundation.sql and 002_family_reading.sql.
-- Reject inconsistent historical records; do not delete or reassign them.
BEGIN;
SET LOCAL lock_timeout = '15s';
SELECT pg_advisory_xact_lock(628846304910137821::bigint);
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM book_favorites r LEFT JOIN books b ON b.id=r.book_id AND b.owner_id=r.owner_id WHERE b.id IS NULL)
       OR EXISTS (SELECT 1 FROM reading_progress r LEFT JOIN books b ON b.id=r.book_id AND b.owner_id=r.owner_id WHERE b.id IS NULL) THEN
        RAISE EXCEPTION 'Reading metadata ownership mismatch; manual reconciliation required';
    END IF;
END $$;
CREATE UNIQUE INDEX IF NOT EXISTS books_owner_id_unique ON books(owner_id,id);
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid=to_regclass('book_favorites') AND conname='book_favorites_owner_book_fk' AND contype='f' AND convalidated) THEN
        ALTER TABLE book_favorites ADD CONSTRAINT book_favorites_owner_book_fk
            FOREIGN KEY(owner_id,book_id) REFERENCES books(owner_id,id) ON DELETE CASCADE;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid=to_regclass('reading_progress') AND conname='reading_progress_owner_book_fk' AND contype='f' AND convalidated) THEN
        ALTER TABLE reading_progress ADD CONSTRAINT reading_progress_owner_book_fk
            FOREIGN KEY(owner_id,book_id) REFERENCES books(owner_id,id) ON DELETE CASCADE;
    END IF;
END $$;
COMMIT;
