-- Gemeinsames Passwort für die lokalen Seed-Konten, jeweils mit eigenem Salt.
UPDATE identity.users AS u
SET password_hash = seed.password_hash, role = 'admin'
FROM (VALUES
    ('11111111-1111-1111-1111-111111111111'::uuid, 'jana@example.com', 'pbkdf2-sha256$8bbe2f8ba8d925f66b0e7dce2dc8c290$8d24838dd3ca2f332dd7b23b8f508e2a48bce5a830d21807dba284453e88afdc'),
    ('22222222-2222-2222-2222-222222222222'::uuid, 'benjamin@example.com', 'pbkdf2-sha256$775ab728b07ac7ae933446fd23cfe452$2d8fd01e655334fb9d71d7682ad55c0e750c35ba2018020698aa455f0dfca896'),
    ('33333333-3333-3333-3333-333333333333'::uuid, 'maximilian@example.com', 'pbkdf2-sha256$d76dc0495f6c14efc0b1ff117268ed41$f219f98cd43ff1532a60f0486d6eede33a58c5693e564d26259b65129bc8b243')
) AS seed(id, email, password_hash)
WHERE u.id = seed.id AND lower(u.email) = seed.email AND u.password_hash = 'dummy-hash';
