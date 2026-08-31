UPDATE dbo.ReleaseSettings
SET SettingValue = N'ACTIVE'
WHERE SettingKey = N'DeploymentMode';

UPDATE dbo.ReleaseAudit
SET EventCode = N'RELEASE_ACTIVE'
WHERE ReleaseAuditId = 101;
