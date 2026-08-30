DELETE FROM dbo.FeatureFlags;

INSERT INTO dbo.FeatureFlags (FeatureFlagId, FeatureKey, IsEnabled)
VALUES
    (801, N'BatchScheduling', 0),
    (802, N'UsageSummaries', 1);
