SET NOCOUNT ON;
SELECT COUNT(*) FROM dbo.ReleaseAudit WHERE ReleaseAuditId = 1 AND EventCode = N'RELEASE_READY';
