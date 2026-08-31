DELETE FROM dbo.ReleaseAudit;
DELETE FROM dbo.ReleaseSettings;

INSERT INTO dbo.ReleaseSettings (SettingKey, SettingValue)
VALUES (N'DeploymentMode', N'STAGED');

INSERT INTO dbo.ReleaseAudit (ReleaseAuditId, EventCode)
VALUES (101, N'RELEASE_PENDING');
