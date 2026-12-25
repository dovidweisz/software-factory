-- Intentional regression: each project should accept the same label.
CREATE UNIQUE INDEX unique_label ON items (label);
