BEGIN TRANSACTION;

UPDATE dbo.ReleaseSettings
SET SettingValue = N'stable'
WHERE SettingKey = N'ReleaseChannel';

UPDATE dbo.ReleaseAudit
SET EventCode = N'RELEASE_READY'
WHERE ReleaseAuditId = 1;

COMMIT TRANSACTION;
