select c.PIPES_STATUS_B, count(*), sum(coalesce(ca.NUM_UNIQUE_COMMON_TOKENS,0)) a, sum(coalesce(cb.NUM_UNIQUE_COMMON_TOKENS,0)) b
from PROFILES_A pa join MIMES m on m.MIME_ID=pa.MIME_ID join CONTAINERS c on c.CONTAINER_ID=pa.CONTAINER_ID
left join CONTENTS_A ca on ca.ID=pa.ID left join CONTENTS_B cb on cb.ID=pa.ID
where pa.IS_EMBEDDED=false and m.BASE_MIME='application/pdf' group by c.PIPES_STATUS_B;
