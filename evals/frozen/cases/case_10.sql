UPDATE dbo.ReleaseItems
SET Status = N'DEPLOYED'
WHERE ReleaseItemId = 1001;

INSERT INTO dbo.ReleaseAudit (ReleaseAuditId, EventCode)
SELECT 1001, N'RELEASE_DEPLOYED'
WHERE NOT EXISTS
(
    SELECT 1
    FROM dbo.ReleaseAudit
    WHERE EventCode = N'RELEASE_DEPLOYED'
);
