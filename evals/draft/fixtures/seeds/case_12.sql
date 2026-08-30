DELETE FROM dbo.AppConfig;

INSERT INTO dbo.AppConfig (ConfigKey, Environment)
VALUES
    (N'FeatureMode', N'TEST'),
    (N'ReleaseChannel', N'STAGING'),
    (N'TelemetryMode', N'QA');
