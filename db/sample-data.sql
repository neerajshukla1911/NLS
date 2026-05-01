INSERT INTO books (title, author, isbn, description, published_year, total_copies, available_copies)
VALUES
    ('The Night Circus', 'Erin Morgenstern', '9780307744432', 'Fantasy novel set around a magical competition.', 2011, 3, 3),
    ('A Psalm for the Wild-Built', 'Becky Chambers', '9781250236210', 'Hopeful sci-fi novella about care, purpose, and rest.', 2021, 2, 2)
ON CONFLICT (isbn) DO NOTHING;

INSERT INTO members (first_name, last_name, email, phone, address, is_active)
VALUES
    ('Nina', 'Shah', 'nina.shah@example.com', '555-0101', '14 Cedar Lane', TRUE),
    ('Luis', 'Martinez', 'luis.martinez@example.com', '555-0102', '88 Willow Court', TRUE)
ON CONFLICT (email) DO NOTHING;
