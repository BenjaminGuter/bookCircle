ALTER TABLE circles.reading_circles ADD COLUMN is_open boolean NOT NULL DEFAULT true;
ALTER TABLE discussion.threads ADD COLUMN is_closed boolean NOT NULL DEFAULT false;
