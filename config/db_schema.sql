CREATE DATABASE IF NOT EXISTS activity_tracker;
USE activity_tracker;

CREATE TABLE IF NOT EXISTS user_activities (
    id CHAR(36) PRIMARY KEY,
    event_id CHAR(36) NOT NULL UNIQUE,
    user_id VARCHAR(255) NOT NULL,
    activity_type VARCHAR(255) NOT NULL,
    timestamp DATETIME NOT NULL,
    details JSON NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_activities_user_id (user_id),
    INDEX idx_user_activities_timestamp (timestamp)
);

CREATE TABLE IF NOT EXISTS processed_events (
    event_id CHAR(36) PRIMARY KEY,
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO user_activities (id, event_id, user_id, activity_type, timestamp, details)
VALUES
(UUID(), '11111111-1111-1111-1111-111111111111', 'user-001', 'login', '2026-03-01 09:10:00', JSON_OBJECT('ip', '10.1.1.1')),
(UUID(), '22222222-2222-2222-2222-222222222222', 'user-001', 'view_dashboard', '2026-03-01 09:11:00', JSON_OBJECT('section', 'overview')),
(UUID(), '33333333-3333-3333-3333-333333333333', 'user-002', 'create_project', '2026-03-01 09:12:00', JSON_OBJECT('project', 'Alpha')),
(UUID(), '44444444-4444-4444-4444-444444444444', 'user-003', 'logout', '2026-03-01 09:13:00', JSON_OBJECT('reason', 'manual')),
(UUID(), '55555555-5555-5555-5555-555555555555', 'user-004', 'login', '2026-03-01 09:14:00', JSON_OBJECT('ip', '10.1.1.4'))
ON DUPLICATE KEY UPDATE event_id = VALUES(event_id);

INSERT INTO processed_events (event_id)
VALUES
('11111111-1111-1111-1111-111111111111'),
('22222222-2222-2222-2222-222222222222'),
('33333333-3333-3333-3333-333333333333'),
('44444444-4444-4444-4444-444444444444'),
('55555555-5555-5555-5555-555555555555')
ON DUPLICATE KEY UPDATE event_id = VALUES(event_id);
