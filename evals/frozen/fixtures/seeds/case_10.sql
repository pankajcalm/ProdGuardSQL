DELETE FROM dbo.ReleaseAudit;
DELETE FROM dbo.ReleaseItems;

INSERT INTO dbo.ReleaseItems (ReleaseItemId, ReleaseCode, Status)
VALUES (1001, N'RELEASE-1001', N'STAGED');

INSERT INTO dbo.ReleaseAudit (ReleaseAuditId, EventCode)
VALUES (1001, N'RELEASE_STARTED');
