SET NOCOUNT ON;
SELECT COUNT(*) FROM dbo.ReleaseSettings WHERE SettingKey = N'ReleaseChannel' AND SettingValue = N'preview';
