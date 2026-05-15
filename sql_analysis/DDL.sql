CREATE DATABASE IF NOT EXISTS cricket_analysis;
USE cricket_analysis;

-- Matches Table
CREATE TABLE matches (
    match_id INT AUTO_INCREMENT PRIMARY KEY,
    team1 VARCHAR(50) NOT NULL,
    team2 VARCHAR(50) NOT NULL,
    winner VARCHAR(50),
    ground VARCHAR(100),
    match_date DATE,
    match_order VARCHAR(50),
    url VARCHAR(200) NOT NULL UNIQUE
);


-- Match Stats Table (batting)
CREATE TABLE batting_stats (
    id INT AUTO_INCREMENT PRIMARY KEY UNIQUE,
    match_id INT NOT NULL,
    team VARCHAR(50),
    player_id INT NOT NULL,

    runs_scored INT NOT NULL,
    balls_faced INT NOT NULL,
    minutes_played INT,
    fours INT DEFAULT 0,
    sixes INT DEFAULT 0,
    strike_rate DECIMAL(5,2),
    dismissal_info VARCHAR(100),
    
    -- Fall of Wicket columns
    wicket_number INT,
    score_at_fall INT,
    over_at_fall DECIMAL(4,1),

    FOREIGN KEY (match_id) REFERENCES matches(match_id),
    FOREIGN KEY (player_id) REFERENCES player_profile(id)
);

-- Match stats table (bowling)
CREATE TABLE bowling_stats (
    id INT AUTO_INCREMENT PRIMARY KEY UNIQUE,
    match_id INT NOT NULL,
    team VARCHAR(50),
    player_id INT NOT NULL,

    overs_bowled DECIMAL(4,1) NOT NULL,
    maidens INT DEFAULT 0,
    runs_conceded INT NOT NULL,
    wickets_taken INT DEFAULT 0,
    economy_rate DECIMAL(5,2),
    dot_balls INT DEFAULT 0,
    wides INT DEFAULT 0,
    no_balls INT DEFAULT 0,

    FOREIGN KEY (match_id) REFERENCES matches(match_id),
    FOREIGN KEY (player_id) REFERENCES player_profile(id)
);

-- Player Profile Table
CREATE TABLE player_profile (
    id INT AUTO_INCREMENT PRIMARY KEY UNIQUE,
    full_name VARCHAR(100),
    born VARCHAR(50),
    age INT,
    batting_style VARCHAR(50),
    bowling_style VARCHAR(50),
    playing_role VARCHAR(50),
    link VARCHAR(200)
);

-- Player Stats Table (Batting)
CREATE TABLE player_stats (
    id INT AUTO_INCREMENT PRIMARY KEY,
    player_id INT NOT NULL,
    format VARCHAR(20),
    matches INT,
    innings INT,
    not_outs INT,
    runs INT,
    highest_score VARCHAR(10),
    average DECIMAL(5,2),
    balls_faced INT,
    strike_rate DECIMAL(5,2),
    hundreds INT,
    fifties INT,
    fours INT,
    sixes INT,
    catches INT,
    stumpings INT,
    FOREIGN KEY (player_id) REFERENCES player_profile(id)
);

-- Player Records Table
CREATE TABLE player_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    player_id INT NOT NULL,
    record_title VARCHAR(255),
    competition VARCHAR(100),
    record_url VARCHAR(300),
    FOREIGN KEY (player_id) REFERENCES player_profile(id)
);

-- Player Recent Matches Table
CREATE TABLE player_recent_matches (
    id INT AUTO_INCREMENT PRIMARY KEY,
    player_id INT NOT NULL,
    match_info VARCHAR(100),
    batting_score VARCHAR(20),
    bowling_figures VARCHAR(20),
    match_date DATE,
    ground VARCHAR(100),
    format VARCHAR(50),
    scorecard_url VARCHAR(300),
    FOREIGN KEY (player_id) REFERENCES player_profile(id)
);

INSERT INTO matches (team1, team2, winner, ground, match_date, url)
VALUES
('England', 'Pakistan', 'England', 'Melbourne', STR_TO_DATE('Nov 13, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/england-vs-pakistan-final-1298179/full-scorecard'),
('England', 'India', 'England', 'Adelaide', STR_TO_DATE('Nov 10, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/england-vs-india-2nd-semi-final-1298178/full-scorecard'),
('New Zealand', 'Pakistan', 'Pakistan', 'Sydney', STR_TO_DATE('Nov 9, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/new-zealand-vs-pakistan-1st-semi-final-1298177/full-scorecard'),
('India', 'Zimbabwe', 'India', 'Melbourne', STR_TO_DATE('Nov 6, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/india-vs-zimbabwe-42nd-match-group-2-1298176/full-scorecard'),
('Bangladesh', 'Pakistan', 'Pakistan', 'Adelaide', STR_TO_DATE('Nov 6, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/bangladesh-vs-pakistan-41st-match-group-2-1298175/full-scorecard'),
('Netherlands', 'South Africa', 'Netherlands', 'Adelaide', STR_TO_DATE('Nov 6, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/netherlands-vs-south-africa-40th-match-group-2-1298174/full-scorecard'),
('England', 'Sri Lanka', 'England', 'Sydney', STR_TO_DATE('Nov 5, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/england-vs-sri-lanka-39th-match-group-1-1298173/full-scorecard'),
('Australia', 'Afghanistan', 'Australia', 'Adelaide', STR_TO_DATE('Nov 4, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/australia-vs-afghanistan-38th-match-group-1-1298172/full-scorecard'),
('Ireland', 'New Zealand', 'New Zealand', 'Adelaide', STR_TO_DATE('Nov 4, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/ireland-vs-new-zealand-37th-match-group-1-1298171/full-scorecard'),
('Pakistan', 'South Africa', 'Pakistan', 'Sydney', STR_TO_DATE('Nov 3, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/pakistan-vs-south-africa-36th-match-group-2-1298170/full-scorecard'),
('Bangladesh', 'India', 'India', 'Adelaide', STR_TO_DATE('Nov 2, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/bangladesh-vs-india-35th-match-group-2-1298169/full-scorecard'),
('Netherlands', 'Zimbabwe', 'Netherlands', 'Adelaide', STR_TO_DATE('Nov 2, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/netherlands-vs-zimbabwe-34th-match-group-2-1298168/full-scorecard'),
('England', 'New Zealand', 'England', 'Brisbane', STR_TO_DATE('Nov 1, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/england-vs-new-zealand-33rd-match-group-1-1298167/full-scorecard'),
('Afghanistan', 'Sri Lanka', 'Sri Lanka', 'Brisbane', STR_TO_DATE('Nov 1, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/afghanistan-vs-sri-lanka-32nd-match-group-1-1298166/full-scorecard'),
('Australia', 'Ireland', 'Australia', 'Brisbane', STR_TO_DATE('Oct 31, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/australia-vs-ireland-31st-match-group-1-1298165/full-scorecard'),
('India', 'South Africa', 'South Africa', 'Perth', STR_TO_DATE('Oct 30, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/india-vs-south-africa-30th-match-group-2-1298164/full-scorecard'),
('Netherlands', 'Pakistan', 'Pakistan', 'Perth', STR_TO_DATE('Oct 30, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/netherlands-vs-pakistan-29th-match-group-2-1298163/full-scorecard'),
('Bangladesh', 'Zimbabwe', 'Bangladesh', 'Brisbane', STR_TO_DATE('Oct 30, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/bangladesh-vs-zimbabwe-28th-match-group-2-1298162/full-scorecard'),
('New Zealand', 'Sri Lanka', 'New Zealand', 'Sydney', STR_TO_DATE('Oct 29, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/new-zealand-vs-sri-lanka-27th-match-group-1-1298161/full-scorecard'),
('Pakistan', 'Zimbabwe', 'Zimbabwe', 'Perth', STR_TO_DATE('Oct 27, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/pakistan-vs-zimbabwe-24th-match-group-2-1298158/full-scorecard'),
('India', 'Netherlands', 'India', 'Sydney', STR_TO_DATE('Oct 27, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/india-vs-netherlands-23rd-match-group-2-1298157/full-scorecard'),
('Bangladesh', 'South Africa', 'South Africa', 'Sydney', STR_TO_DATE('Oct 27, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/bangladesh-vs-south-africa-22nd-match-group-2-1298156/full-scorecard'),
('England', 'Ireland', 'Ireland', 'Melbourne', STR_TO_DATE('Oct 26, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/england-vs-ireland-20th-match-group-1-1298154/full-scorecard'),
('Australia', 'Sri Lanka', 'Australia', 'Perth', STR_TO_DATE('Oct 25, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/australia-vs-sri-lanka-19th-match-group-1-1298153/full-scorecard'),
('South Africa', 'Zimbabwe', 'no result', 'Hobart', STR_TO_DATE('Oct 24, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/south-africa-vs-zimbabwe-18th-match-group-2-1298152/full-scorecard'),
('Bangladesh', 'Netherlands', 'Bangladesh', 'Hobart', STR_TO_DATE('Oct 24, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/bangladesh-vs-netherlands-17th-match-group-2-1298151/full-scorecard'),
('India', 'Pakistan', 'India', 'Melbourne', STR_TO_DATE('Oct 23, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/india-vs-pakistan-16th-match-group-2-1298150/full-scorecard'),
('Ireland', 'Sri Lanka', 'Sri Lanka', 'Hobart', STR_TO_DATE('Oct 23, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/ireland-vs-sri-lanka-15th-match-group-1-1298149/full-scorecard'),
('Afghanistan', 'England', 'England', 'Perth', STR_TO_DATE('Oct 22, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/afghanistan-vs-england-14th-match-group-1-1298148/full-scorecard'),
('Australia', 'New Zealand', 'New Zealand', 'Sydney', STR_TO_DATE('Oct 22, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/australia-vs-new-zealand-13th-match-group-1-1298147/full-scorecard'),
('Scotland', 'Zimbabwe', 'Zimbabwe', 'Hobart', STR_TO_DATE('Oct 21, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/scotland-vs-zimbabwe-12th-match-first-round-group-b-1298146/full-scorecard'),
('Ireland', 'West Indies', 'Ireland', 'Hobart', STR_TO_DATE('Oct 21, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/ireland-vs-west-indies-11th-match-first-round-group-b-1298145/full-scorecard'),
('Namibia', 'U.A.E.', 'U.A.E.', 'Geelong', STR_TO_DATE('Oct 20, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/namibia-vs-united-arab-emirates-10th-match-first-round-group-a-1298144/full-scorecard'),
('Netherlands', 'Sri Lanka', 'Sri Lanka', 'Geelong', STR_TO_DATE('Oct 20, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/netherlands-vs-sri-lanka-9th-match-first-round-group-a-1298143/full-scorecard'),
('West Indies', 'Zimbabwe', 'West Indies', 'Hobart', STR_TO_DATE('Oct 19, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/west-indies-vs-zimbabwe-8th-match-first-round-group-b-1298142/full-scorecard'),
('Ireland', 'Scotland', 'Ireland', 'Hobart', STR_TO_DATE('Oct 19, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/ireland-vs-scotland-7th-match-first-round-group-b-1298141/full-scorecard'),
('Sri Lanka', 'U.A.E.', 'Sri Lanka', 'Geelong', STR_TO_DATE('Oct 18, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/sri-lanka-vs-united-arab-emirates-6th-match-first-round-group-a-1298140/full-scorecard'),
('Namibia', 'Netherlands', 'Netherlands', 'Geelong', STR_TO_DATE('Oct 18, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/namibia-vs-netherlands-5th-match-first-round-group-a-1298139/full-scorecard'),
('Ireland', 'Zimbabwe', 'Zimbabwe', 'Hobart', STR_TO_DATE('Oct 17, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/ireland-vs-zimbabwe-4th-match-first-round-group-b-1298138/full-scorecard'),
('Scotland', 'West Indies', 'Scotland', 'Hobart', STR_TO_DATE('Oct 17, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/scotland-vs-west-indies-3rd-match-first-round-group-b-1298137/full-scorecard'),
('Netherlands', 'U.A.E.', 'Netherlands', 'Geelong', STR_TO_DATE('Oct 16, 2022', '%b %d, %Y'), 'https://www.espncricinfo.com/series/icc-men-s-t20-world-cup-2022-23-1298134/netherlands-vs-united-arab-emirates-2nd-match-first-round-group-a-1298136/full-scorecard');
