-- ============================================================
-- Praana Wellness App  |  MySQL 8 schema
-- Engine: InnoDB   Charset: utf8mb4
-- Tables are grouped: people, plans, content, live classes,
-- gallery, and member activity.
-- ============================================================

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- ------------------------------------------------------------
-- PEOPLE
-- ------------------------------------------------------------
CREATE TABLE users (
  id               BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  name             VARCHAR(120)  NOT NULL,
  email            VARCHAR(190)  NOT NULL,
  password_hash    VARCHAR(255)  NOT NULL,
  phone            VARCHAR(20)   NULL,
  avatar_url       VARCHAR(500)  NULL,
  role             ENUM('member','admin') NOT NULL DEFAULT 'member',
  status           ENUM('active','blocked') NOT NULL DEFAULT 'active',
  last_active_at   DATETIME      NULL,
  created_at       TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at       TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_users_email (email),
  KEY idx_users_role (role)
) ENGINE=InnoDB;

CREATE TABLE user_settings (
  user_id              BIGINT UNSIGNED NOT NULL,
  class_reminders      TINYINT(1) NOT NULL DEFAULT 1,
  daily_reminder       TINYINT(1) NOT NULL DEFAULT 0,
  daily_reminder_time  TIME       NOT NULL DEFAULT '07:00:00',
  PRIMARY KEY (user_id),
  CONSTRAINT fk_settings_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE password_resets (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id     BIGINT UNSIGNED NOT NULL,
  token_hash  CHAR(64)  NOT NULL,
  expires_at  DATETIME  NOT NULL,
  used_at     DATETIME  NULL,
  created_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_reset_token (token_hash),
  CONSTRAINT fk_reset_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE instructors (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  name        VARCHAR(120) NOT NULL,
  title       VARCHAR(120) NULL,           -- e.g. "Senior instructor"
  bio         TEXT         NULL,
  photo_url   VARCHAR(500) NULL,
  is_active   TINYINT(1)   NOT NULL DEFAULT 1,
  created_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id)
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- PLANS, SUBSCRIPTIONS, PAYMENTS
-- A member is "Pro" while they have a subscription that is
-- 'trialing' or 'active' and whose current_period_end is in the future.
-- ------------------------------------------------------------
CREATE TABLE plans (
  id             SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
  code           VARCHAR(30)   NOT NULL,    -- monthly, quarterly, yearly
  name           VARCHAR(60)   NOT NULL,
  price          DECIMAL(10,2) NOT NULL,
  currency       CHAR(3)       NOT NULL DEFAULT 'INR',
  duration_days  SMALLINT UNSIGNED NOT NULL,
  trial_days     SMALLINT UNSIGNED NOT NULL DEFAULT 7,
  badge_text     VARCHAR(30)   NULL,        -- e.g. "BEST VALUE"
  sort_order     SMALLINT      NOT NULL DEFAULT 0,
  is_active      TINYINT(1)    NOT NULL DEFAULT 1,
  PRIMARY KEY (id),
  UNIQUE KEY uq_plans_code (code)
) ENGINE=InnoDB;

CREATE TABLE subscriptions (
  id                    BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id               BIGINT UNSIGNED NOT NULL,
  plan_id               SMALLINT UNSIGNED NOT NULL,
  status                ENUM('trialing','active','cancelled','expired') NOT NULL,
  source                ENUM('payment','trial','admin') NOT NULL DEFAULT 'payment',
  started_at            DATETIME NOT NULL,
  trial_ends_at         DATETIME NULL,
  current_period_end    DATETIME NOT NULL,
  cancelled_at          DATETIME NULL,
  provider_ref          VARCHAR(120) NULL,   -- Razorpay subscription id, later
  created_at            TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_sub_user_status (user_id, status, current_period_end),
  CONSTRAINT fk_sub_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_sub_plan FOREIGN KEY (plan_id) REFERENCES plans(id)
) ENGINE=InnoDB;

CREATE TABLE payments (
  id                   BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  subscription_id      BIGINT UNSIGNED NOT NULL,
  user_id              BIGINT UNSIGNED NOT NULL,
  amount               DECIMAL(10,2) NOT NULL,
  currency             CHAR(3)       NOT NULL DEFAULT 'INR',
  provider             VARCHAR(30)   NOT NULL DEFAULT 'razorpay',
  provider_payment_id  VARCHAR(120)  NULL,
  status               ENUM('pending','paid','failed','refunded') NOT NULL DEFAULT 'pending',
  paid_at              DATETIME NULL,
  created_at           TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_pay_user (user_id),
  CONSTRAINT fk_pay_sub  FOREIGN KEY (subscription_id) REFERENCES subscriptions(id) ON DELETE CASCADE,
  CONSTRAINT fk_pay_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- CONTENT: categories, asanas (+ steps), videos
-- access = 'free' or 'pro'  ->  Pro items show a lock for free members
-- ------------------------------------------------------------
CREATE TABLE categories (
  id          SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
  type        ENUM('asana','video') NOT NULL,
  name        VARCHAR(60) NOT NULL,
  sort_order  SMALLINT    NOT NULL DEFAULT 0,
  PRIMARY KEY (id),
  UNIQUE KEY uq_cat (type, name)
) ENGINE=InnoDB;

CREATE TABLE asanas (
  id             BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  name           VARCHAR(120) NOT NULL,
  sanskrit_name  VARCHAR(160) NULL,
  category_id    SMALLINT UNSIGNED NOT NULL,
  level          ENUM('Beginner','Intermediate','Advanced') NOT NULL DEFAULT 'Beginner',
  duration_text  VARCHAR(30)  NULL,          -- e.g. "2 min"
  benefits       JSON         NULL,          -- ["Balance","Focus","Hip opening"]
  safety_tip     TEXT         NULL,
  cover_image_url VARCHAR(500) NULL,         -- outline picture for the library card
  access         ENUM('free','pro') NOT NULL DEFAULT 'free',
  sort_order     INT          NOT NULL DEFAULT 0,
  is_published   TINYINT(1)   NOT NULL DEFAULT 1,
  created_at     TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at     TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_asana_list (is_published, sort_order),
  KEY idx_asana_cat (category_id),
  CONSTRAINT fk_asana_cat FOREIGN KEY (category_id) REFERENCES categories(id)
) ENGINE=InnoDB;

CREATE TABLE asana_steps (
  id            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  asana_id      BIGINT UNSIGNED NOT NULL,
  step_no       TINYINT UNSIGNED NOT NULL,
  title         VARCHAR(160) NOT NULL,
  instruction   TEXT         NOT NULL,
  breathing_cue VARCHAR(160) NULL,
  image_url     VARCHAR(500) NULL,          -- outline picture for this step
  PRIMARY KEY (id),
  UNIQUE KEY uq_step (asana_id, step_no),
  CONSTRAINT fk_step_asana FOREIGN KEY (asana_id) REFERENCES asanas(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE videos (
  id               BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  title            VARCHAR(190) NOT NULL,
  description      TEXT         NULL,
  category_id      SMALLINT UNSIGNED NOT NULL,
  instructor_id    BIGINT UNSIGNED NULL,
  level            ENUM('Beginner','Intermediate','All levels') NOT NULL DEFAULT 'Beginner',
  duration_seconds INT UNSIGNED NOT NULL DEFAULT 0,
  video_url        VARCHAR(500) NOT NULL,   -- YouTube / Vimeo / Bunny link pasted by admin
  video_provider   ENUM('youtube','vimeo','bunny','other') NOT NULL DEFAULT 'youtube',
  thumbnail_url    VARCHAR(500) NULL,
  access           ENUM('free','pro') NOT NULL DEFAULT 'free',
  is_featured      TINYINT(1)   NOT NULL DEFAULT 0,
  view_count       INT UNSIGNED NOT NULL DEFAULT 0,
  is_published     TINYINT(1)   NOT NULL DEFAULT 1,
  created_at       TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at       TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_video_list (is_published, created_at),
  KEY idx_video_cat (category_id),
  CONSTRAINT fk_video_cat  FOREIGN KEY (category_id)   REFERENCES categories(id),
  CONSTRAINT fk_video_inst FOREIGN KEY (instructor_id) REFERENCES instructors(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- LIVE CLASSES (Zoom link only; the app opens the link)
-- Times are stored in UTC and shown in IST by the apps.
-- ------------------------------------------------------------
CREATE TABLE live_classes (
  id            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  title         VARCHAR(190) NOT NULL,
  instructor_id BIGINT UNSIGNED NULL,
  level         ENUM('Beginner','Intermediate','All levels') NOT NULL DEFAULT 'Beginner',
  starts_at     DATETIME     NOT NULL,
  duration_min  SMALLINT UNSIGNED NOT NULL DEFAULT 45,
  zoom_url      VARCHAR(500) NOT NULL,
  access        ENUM('free','pro') NOT NULL DEFAULT 'free',
  status        ENUM('scheduled','live','completed','cancelled') NOT NULL DEFAULT 'scheduled',
  created_at    TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_class_start (starts_at),
  KEY idx_class_status (status, starts_at),
  CONSTRAINT fk_class_inst FOREIGN KEY (instructor_id) REFERENCES instructors(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- GALLERY (everyone can view; admin uploads)
-- ------------------------------------------------------------
CREATE TABLE albums (
  id          SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
  name        VARCHAR(80) NOT NULL,
  sort_order  SMALLINT    NOT NULL DEFAULT 0,
  PRIMARY KEY (id),
  UNIQUE KEY uq_album_name (name)
) ENGINE=InnoDB;

CREATE TABLE photos (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  album_id    SMALLINT UNSIGNED NOT NULL,
  caption     VARCHAR(190) NOT NULL,
  image_url   VARCHAR(500) NOT NULL,
  sort_order  INT       NOT NULL DEFAULT 0,
  created_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_photo_album (album_id, created_at),
  CONSTRAINT fk_photo_album FOREIGN KEY (album_id) REFERENCES albums(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- MEMBER ACTIVITY (profile stats, streaks, favourites, badges)
-- ------------------------------------------------------------
CREATE TABLE user_favorites (
  user_id     BIGINT UNSIGNED NOT NULL,
  item_type   ENUM('video','asana') NOT NULL,
  item_id     BIGINT UNSIGNED NOT NULL,
  created_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, item_type, item_id),
  CONSTRAINT fk_fav_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE video_progress (
  user_id          BIGINT UNSIGNED NOT NULL,
  video_id         BIGINT UNSIGNED NOT NULL,
  seconds_watched  INT UNSIGNED NOT NULL DEFAULT 0,
  completed        TINYINT(1)   NOT NULL DEFAULT 0,
  updated_at       TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, video_id),
  CONSTRAINT fk_prog_user  FOREIGN KEY (user_id)  REFERENCES users(id)  ON DELETE CASCADE,
  CONSTRAINT fk_prog_video FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- One row per practice. Minutes, streak and weekly chart are calculated from this.
CREATE TABLE practice_logs (
  id            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id       BIGINT UNSIGNED NOT NULL,
  source_type   ENUM('video','asana','live_class','breathing') NOT NULL,
  source_id     BIGINT UNSIGNED NULL,
  minutes       SMALLINT UNSIGNED NOT NULL,
  practiced_on  DATE NOT NULL,
  created_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_practice_user_day (user_id, practiced_on),
  CONSTRAINT fk_practice_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE badges (
  id           SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
  code         VARCHAR(40)  NOT NULL,       -- first_breath, streak_3, early_bird ...
  name         VARCHAR(80)  NOT NULL,
  description  VARCHAR(190) NULL,
  icon         VARCHAR(20)  NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_badge_code (code)
) ENGINE=InnoDB;

CREATE TABLE user_badges (
  user_id    BIGINT UNSIGNED NOT NULL,
  badge_id   SMALLINT UNSIGNED NOT NULL,
  earned_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, badge_id),
  CONSTRAINT fk_ub_user  FOREIGN KEY (user_id)  REFERENCES users(id)  ON DELETE CASCADE,
  CONSTRAINT fk_ub_badge FOREIGN KEY (badge_id) REFERENCES badges(id) ON DELETE CASCADE
) ENGINE=InnoDB;

SET FOREIGN_KEY_CHECKS = 1;

-- ------------------------------------------------------------
-- Handy view: who is Pro right now
-- ------------------------------------------------------------
CREATE OR REPLACE VIEW v_user_access AS
SELECT u.id AS user_id,
       CASE WHEN EXISTS (
         SELECT 1 FROM subscriptions s
         WHERE s.user_id = u.id
           AND s.status IN ('trialing','active')
           AND s.current_period_end > NOW()
       ) THEN 'pro' ELSE 'free' END AS tier
FROM users u;

-- Note: Laravel adds its own `personal_access_tokens` table (Sanctum) for API login.
