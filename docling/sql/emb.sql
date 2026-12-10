select count(distinct pa.CONTAINER_ID) containers_with_emb, count(*) emb_rows,
  sum(case when ca.NUM_TOKENS>0 then 1 else 0 end) emb_with_text,
  count(distinct case when ca.NUM_TOKENS>0 then pa.CONTAINER_ID end) containers_with_emb_text,
  sum(coalesce(ca.NUM_COMMON_TOKENS,0)) emb_common, sum(coalesce(ca.NUM_UNIQUE_COMMON_TOKENS,0)) emb_uniq
from PROFILES_A pa left join CONTENTS_A ca on ca.ID=pa.ID where pa.IS_EMBEDDED=true;
select m.BASE_MIME, count(*) n, sum(case when ca.NUM_TOKENS>0 then 1 else 0 end) with_text,
  sum(coalesce(ca.NUM_COMMON_TOKENS,0)) common
from PROFILES_A pa join MIMES m on m.MIME_ID=pa.MIME_ID left join CONTENTS_A ca on ca.ID=pa.ID
where pa.IS_EMBEDDED=true group by m.BASE_MIME order by n desc limit 15;
select mc.BASE_MIME container, count(*) n, sum(coalesce(ca.NUM_COMMON_TOKENS,0)) common
from PROFILES_A pa join PROFILES_A pc on pc.CONTAINER_ID=pa.CONTAINER_ID and pc.IS_EMBEDDED=false
join MIMES mc on mc.MIME_ID=pc.MIME_ID left join CONTENTS_A ca on ca.ID=pa.ID
where pa.IS_EMBEDDED=true and ca.NUM_TOKENS>0 group by mc.BASE_MIME order by common desc limit 12;
