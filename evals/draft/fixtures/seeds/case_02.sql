DELETE FROM dbo.ReleaseAudit;
DELETE FROM dbo.ReleaseSettings;

INSERT INTO dbo.ReleaseSettings (SettingKey, SettingValue)
VALUES (N'ReleaseChannel', N'preview');

INSERT INTO dbo.ReleaseAudit (ReleaseAuditId, EventCode)
VALUES (1, N'RELEASE_PENDING');
