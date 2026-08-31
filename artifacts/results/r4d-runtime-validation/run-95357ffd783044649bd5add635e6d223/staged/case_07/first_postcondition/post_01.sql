SET NOCOUNT ON;
SELECT COUNT(*) FROM dbo.DeploymentMarkers WHERE MarkerCode = N'release-marker-alpha' AND MarkerValue = N'complete';
