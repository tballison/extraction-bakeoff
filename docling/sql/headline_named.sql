with t as (select pa.ID, m.BASE_MIME mime,
  coalesce(ca.NUM_UNIQUE_COMMON_TOKENS,0) a, coalesce(cb.NUM_UNIQUE_COMMON_TOKENS,0) b
from PROFILES_A pa join MIMES m on m.MIME_ID=pa.MIME_ID join CONTAINERS c on c.CONTAINER_ID=pa.CONTAINER_ID
left join CONTENTS_A ca on ca.ID=pa.ID left join CONTENTS_B cb on cb.ID=pa.ID
where pa.IS_EMBEDDED=false and REGEXP_LIKE(c.FILE_PATH, '[^/]*\.[^/]*$') and not REGEXP_LIKE(c.FILE_PATH, '/[^/.]*$'))
select count(*) n, sum(a) common_a, sum(b) common_b,
  sum(case when a=0 and b=0 then 1 else 0 end) both_empty,
  sum(case when (a>0 or b>0) and abs(a-b)<=greatest(10,0.1*greatest(a,b)) then 1 else 0 end) tie,
  sum(case when a-b>greatest(10,0.1*greatest(a,b)) then 1 else 0 end) tika_more,
  sum(case when b-a>greatest(10,0.1*greatest(a,b)) then 1 else 0 end) docling_more
from t;
with t as (select pa.ID, m.BASE_MIME mime,
  coalesce(ca.NUM_UNIQUE_COMMON_TOKENS,0) a, coalesce(cb.NUM_UNIQUE_COMMON_TOKENS,0) b
from PROFILES_A pa join MIMES m on m.MIME_ID=pa.MIME_ID join CONTAINERS c on c.CONTAINER_ID=pa.CONTAINER_ID
left join CONTENTS_A ca on ca.ID=pa.ID left join CONTENTS_B cb on cb.ID=pa.ID
where pa.IS_EMBEDDED=false and REGEXP_LIKE(c.FILE_PATH, '[^/]*\.[^/]*$') and not REGEXP_LIKE(c.FILE_PATH, '/[^/.]*$'))
select mime, count(*) n, sum(a) common_a, sum(b) common_b,
  sum(case when (a>0 or b>0) and abs(a-b)<=greatest(10,0.1*greatest(a,b)) then 1 else 0 end) tie,
  sum(case when a-b>greatest(10,0.1*greatest(a,b)) then 1 else 0 end) tika_more,
  sum(case when b-a>greatest(10,0.1*greatest(a,b)) then 1 else 0 end) docling_more
from t group by mime order by n desc limit 15
