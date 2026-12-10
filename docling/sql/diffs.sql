select m.BASE_MIME, c.FILE_PATH, ca.NUM_COMMON_TOKENS a, cb.NUM_COMMON_TOKENS b, cc.DICE_COEFFICIENT, cc.TOP_10_MORE_IN_B
from PROFILES_A pa join MIMES m on m.MIME_ID=pa.MIME_ID join CONTAINERS c on c.CONTAINER_ID=pa.CONTAINER_ID
join CONTENTS_A ca on ca.ID=pa.ID join CONTENTS_B cb on cb.ID=pa.ID join CONTENT_COMPARISONS cc on cc.ID=pa.ID
where pa.IS_EMBEDDED=false and m.BASE_MIME in ('application/vnd.ms-excel','application/rtf') and cb.NUM_COMMON_TOKENS > 1.3*ca.NUM_COMMON_TOKENS and ca.NUM_COMMON_TOKENS>200
order by cb.NUM_COMMON_TOKENS - ca.NUM_COMMON_TOKENS desc limit 16;
