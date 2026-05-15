use cricket_analysis;
select * from matches limit 1;
select count(*) from matches;
select * from matches order by match_order asc;


-- Check data and colums
select * from matches limit 1;
select * from player_profile limit 1;
select * from batting_stats limit 1;
select * from bowling_stats limit 1;
select * from player_stats limit 1;
select * from player_recent_matches limit 1;
select * from player_records limit 1;

-- find the duplicates
select P1.id as P1_id,P2.id as P2_id, P1.full_name as P1_name,P2.full_name as P2_name from player_profile P1 inner join player_profile P2 on P1.full_name = P2.full_name and P1.id != P2.id;
select * from player_profile where full_name = "Timm van der Gugten";

-- delete duplicate records
-- DELETE P1
-- FROM player_profile P1
-- INNER JOIN player_profile P2
--     ON P1.full_name = P2.full_name
--     AND P1.id > P2.id;

select count(*) as bowling from bowling_stats;
select count(*) as battng from batting_stats;
select *  from bowling_stats limit 20;
select * from batting_stats limit 20;



select count(player_id) as stats from player_stats;
select count(*) from player_records;
select * from player_recent_matches;

TRUNCATE TABLE player_stats;
TRUNCATE TABLE player_recent_matches;
TRUNCATE TABLE player_records;

ALTER TABLE player_profile
MODIFY COLUMN born VARCHAR(200);


-- Step 1: Rename existing column
ALTER TABLE matches
RENAME COLUMN match_order TO match_order_old;

-- Step 2: Create new numeric column
ALTER TABLE matches
ADD COLUMN match_order INT;

-- Step 3: Update numeric values

UPDATE matches
SET match_order =
    CASE
        WHEN LOWER(match_order_old) = 'final' THEN 0
        WHEN LOWER(match_order_old) = '1semi-final' THEN -1
        WHEN LOWER(match_order_old) = '2semi-final' THEN -2

        ELSE CAST(
            REPLACE(
                REPLACE(
                    REPLACE(
                        REPLACE(match_order_old, 'st', ''),
                    'nd', ''),
                'rd', ''),
            'th', '')
        AS UNSIGNED)
    END
WHERE match_order_old IS NOT NULL;


UPDATE matches
SET match_order =
    CASE
        WHEN match_order = 0 THEN 300
        WHEN match_order = -1 THEN 100
        WHEN match_order = -2 THEN 200
    END
WHERE match_order IN (0, -1, -2);