DELETE FROM merchant_info_forms
WHERE merchant_id IN ('91471e8e-9c9c-43d6-99b8-25b8aa6163d4', '5f1403d0-2cdb-4cfa-952a-a4cc8a4251aa');

DELETE FROM submission_logs
WHERE merchant_id IN ('91471e8e-9c9c-43d6-99b8-25b8aa6163d4', '5f1403d0-2cdb-4cfa-952a-a4cc8a4251aa');

DELETE FROM merchants
WHERE id IN ('91471e8e-9c9c-43d6-99b8-25b8aa6163d4', '5f1403d0-2cdb-4cfa-952a-a4cc8a4251aa');
