/* NBA ANALYSIS - RUNNING AVERAGES - LAST N GAMES - TWO TEAMS */
USE [SportsAnalytics];
GO

WITH [home_scores] AS 
( 
	SELECT TOP 7 [Home] AS [Team], [HomeScoreQ1] AS Q1, [HomeScoreQ2] AS Q2, [HomeScoreQ3] AS Q3, [HomeScoreQ4] AS Q4, [HomeTotalScore] AS [Total], CASE WHEN [Home] = [Winner] THEN 1 ELSE 0 END [Winner], 'Home' [HomeOrAway] 
	FROM [NBA] WHERE [Home] = 'LA Clippers' AND [LeagueID] = 1 ORDER BY [Date] DESC
), 
[away_scores] AS 
( 
	SELECT TOP 7 [Away] AS [Team], [AwayScoreQ1] AS Q1, [AwayScoreQ2] AS Q2, [AwayScoreQ3] AS Q3, [AwayScoreQ4] AS Q4, [AwayTotalScore] AS [Total], CASE WHEN [Away] = [Winner] THEN 1 ELSE 0 END [Winner], 'Away' [HomeOrAway] 
	FROM [NBA] WHERE [Away] = 'Cleveland Cavaliers' AND [LeagueID] = 1 ORDER BY [Date] DESC
), 
[average_points_score] AS 
( 
	SELECT * FROM [home_scores] UNION ALL SELECT * FROM [away_scores] 
) 
SELECT [Team], AVG(Q1) AS Avg_Q1, AVG(Q2) AS Avg_Q2, AVG(Q3) AS Avg_Q3, AVG(Q4) AS Avg_Q4, AVG(Total) AS Avg_Total,	SUM([Winner]) [TotalWins], [HomeOrAway] 
FROM [average_points_score] 
GROUP BY [Team], [HomeOrAway] 
ORDER BY [Team];

===================================================================================================================================================================================
/* NBA ANALYSIS - RUNNING AVERAGES - LAST N GAMES - ONE TEAM */
USE [SportsAnalytics];
GO

WITH [home_scores] AS 
( 
	SELECT [Date], [Home] AS [Team], [HomeScoreQ1] AS Q1, [HomeScoreQ2] AS Q2, [HomeScoreQ3] AS Q3, [HomeScoreQ4] AS Q4, [HomeTotalScore] AS [Total], CASE WHEN [Home] = [Winner] THEN 1 ELSE 0 END [Winner] 
	FROM [NBA] WHERE [Home] = 'LA Clippers' AND [LeagueID] = 1 
), 
[away_scores] AS 
( 
	SELECT [Date], [Away] AS [Team], [AwayScoreQ1] AS Q1, [AwayScoreQ2] AS Q2, [AwayScoreQ3] AS Q3, [AwayScoreQ4] AS Q4, [AwayTotalScore] AS [Total], CASE WHEN [Away] = [Winner] THEN 1 ELSE 0 END [Winner] 
	FROM [NBA] WHERE [Away] = 'LA Clippers' AND [LeagueID] = 1 
), 
[all_scores] AS 
( 
	SELECT * FROM [home_scores] UNION ALL SELECT * FROM [away_scores] 
), 
[latest_games_scores] AS 
( 
    SELECT TOP 7 [Team], [Q1], [Q2], [Q3], [Q4], [Total], [Winner] FROM [all_scores] ORDER BY [Date] DESC
) 
SELECT [Team], AVG(Q1) AS Avg_Q1, AVG(Q2) AS Avg_Q2, AVG(Q3) AS Avg_Q3, AVG(Q4) AS Avg_Q4, AVG(Total) AS Avg_Total, SUM([Winner]) [TotalWins] 
FROM [latest_games_scores] 
GROUP BY [Team] 
ORDER BY [Team];

===================================================================================================================================================================================
--DROP PROCEDURE [dbo].[SPNBARunningAverages] 
/* STORED PROCEDURE - NBA ANALYSIS - RUNNING AVERAGES - LAST N GAMES - TWO TEAMS */
USE [SportsAnalytics];
GO

CREATE PROCEDURE [dbo].[SPNBARunningAverages] 
    @HomeTeam NVARCHAR(100), 
    @AwayTeam NVARCHAR(100), 
    @LeagueID INT, 
    @NumberOfGames INT = 7   -- Default to 7 if not provided
AS
BEGIN
    SET NOCOUNT ON;

    WITH [home_scores] AS 
    ( 
        SELECT TOP (@NumberOfGames) [Home] AS [Team], [HomeScoreQ1] AS Q1, [HomeScoreQ2] AS Q2, [HomeScoreQ3] AS Q3, [HomeScoreQ4] AS Q4, [HomeTotalScore] AS [Total], CASE WHEN [Home] = [Winner] THEN 1 ELSE 0 END [Winner], 'Home' AS [HomeOrAway] 
        FROM [NBA] 
        WHERE [Home] = @HomeTeam AND [LeagueID] = @LeagueID 
        ORDER BY [Date] DESC
    ), 
    [away_scores] AS 
    ( 
        SELECT TOP (@NumberOfGames) [Away] AS [Team], [AwayScoreQ1] AS Q1, [AwayScoreQ2] AS Q2, [AwayScoreQ3] AS Q3, [AwayScoreQ4] AS Q4, [AwayTotalScore] AS [Total], CASE WHEN [Away] = [Winner] THEN 1 ELSE 0 END [Winner], 'Away' AS [HomeOrAway] 
        FROM [NBA] 
        WHERE [Away] = @AwayTeam AND [LeagueID] = @LeagueID 
        ORDER BY [Date] DESC
    ), 
    [average_points_score] AS 
    ( 
        SELECT * FROM [home_scores] UNION ALL SELECT * FROM [away_scores] 
    ) 
    SELECT [Team], AVG(Q1) AS Avg_Q1, AVG(Q2) AS Avg_Q2, AVG(Q3) AS Avg_Q3, AVG(Q4) AS Avg_Q4, AVG(Total) AS Avg_Total, SUM([Winner]) [TotalWins],	[HomeOrAway] 
    FROM [average_points_score] 
    GROUP BY [Team], [HomeOrAway] 
    ORDER BY [Team];
END
GO

/* EXECUTE STORED PROCEDURE - NBA ANALYSIS - LAST 7 GAMES - TWO TEAMS */
EXEC [dbo].[SPNBARunningAverages] 
    @HomeTeam = 'LA Clippers', 
    @AwayTeam = 'Cleveland Cavaliers', 
    @LeagueID = 1;
	
/* EXECUTE STORED PROCEDURE - NBA ANALYSIS - LAST N GAMES - TWO TEAMS */
EXEC [dbo].[SPNBARunningAverages] 
    @HomeTeam = 'LA Clippers', 
    @AwayTeam = 'Cleveland Cavaliers', 
    @LeagueID = 1, 
    @NumberOfGames = 14;

===================================================================================================================================================================================
--DROP PROCEDURE [dbo].[SPNBALatestGames] 
/* STORED PROCEDURE - NBA ANALYSIS - RUNNING AVERAGE - LAST N GAMES - ONE TEAM */
USE [SportsAnalytics];
GO

CREATE PROCEDURE [dbo].[SPNBALatestGames] 
    @TeamName NVARCHAR(100), 
    @LeagueID INT, 
    @NumberOfGames INT = 7   -- Default to 7 if not provided
AS
BEGIN
    SET NOCOUNT ON;

    WITH [home_scores] AS
    ( 
        SELECT [Date], [Home] AS [Team], [HomeScoreQ1] AS Q1, [HomeScoreQ2] AS Q2, [HomeScoreQ3] AS Q3, [HomeScoreQ4] AS Q4, [HomeTotalScore] AS [Total], CASE WHEN [Home] = [Winner] THEN 1 ELSE 0 END [Winner] 
        FROM [NBA] WHERE [Home] = @TeamName AND [LeagueID] = @LeagueID
    ), 
    [away_scores] AS
    ( 
        SELECT [Date], [Away] AS [Team], [AwayScoreQ1] AS Q1, [AwayScoreQ2] AS Q2, [AwayScoreQ3] AS Q3, [AwayScoreQ4] AS Q4, [AwayTotalScore] AS [Total], CASE WHEN [Away] = [Winner] THEN 1 ELSE 0 END [Winner] 
        FROM [NBA] WHERE [Away] = @TeamName AND [LeagueID] = @LeagueID
    ), 
    [all_scores] AS
    ( 
        SELECT * FROM [home_scores] UNION ALL SELECT * FROM [away_scores] 
    ), 
    [latest_games_scores] AS 
    (
        SELECT TOP (@NumberOfGames) [Team], [Q1], [Q2], [Q3], [Q4], [Total], [Winner] FROM [all_scores] ORDER BY [Date] DESC
    )
    SELECT [Team], AVG(Q1) AS Avg_Q1, AVG(Q2) AS Avg_Q2, AVG(Q3) AS Avg_Q3, AVG(Q4) AS Avg_Q4, AVG(Total) AS Avg_Total, SUM([Winner]) [TotalWins] 
    FROM latest_games_scores 
    GROUP BY [Team] 
    ORDER BY [Team];
END;
GO

/* EXECUTE STORED PROCEDURE - NBA ANALYSIS - LAST 7 GAMES - ONE TEAM */
EXEC [dbo].[SPNBALatestGames]  
    @TeamName = 'LA Clippers', 
    @LeagueID = 1;
	
/* EXECUTE STORED PROCEDURE - NBA ANALYSIS - LAST N GAMES - ONE TEAM */
EXEC [dbo].[SPNBALatestGames] 
    @TeamName = 'LA Clippers', 
    @LeagueID = 1, 
    @NumberOfGames = 14;

===================================================================================================================================================================================
--DROP PROCEDURE [dbo].[SPSoccerRunningAverages]
/* STORED PROCEDURE - SOCCER ANALYSIS - RUNNING AVERAGE - LAST N GAMES - TWO TEAMS */
USE [SportsAnalytics];
GO

CREATE PROCEDURE [dbo].[SPSoccerRunningAverages] 
    @HomeTeam NVARCHAR(100), 
    @AwayTeam NVARCHAR(100), 
    @LeagueID INT, 
    @NumberOfGames INT = 7   -- Default to 7 if not provided
AS
BEGIN
    SET NOCOUNT ON;

    WITH [home_scores] AS 
    ( 
        SELECT TOP (@NumberOfGames) [Home] AS [Team], [HomeScore] AS [Score], CASE WHEN [Home] = [Winner] THEN 1 ELSE 0 END [Winner], 'Home' AS [HomeOrAway] 
        FROM [Soccer] 
        WHERE [Home] = @HomeTeam AND [LeagueID] = @LeagueID 
        ORDER BY [Date] DESC
    ), 
    [away_scores] AS 
    ( 
        SELECT TOP (@NumberOfGames) [Away] AS [Team], [AwayScore] AS [Score], CASE WHEN [Away] = [Winner] THEN 1 ELSE 0 END [Winner], 'Away' AS [HomeOrAway] 
        FROM [Soccer] 
        WHERE [Away] = @AwayTeam AND [LeagueID] = @LeagueID 
        ORDER BY [Date] DESC
    ), 
    [average_points_score] AS 
    ( 
        SELECT * FROM [home_scores] UNION ALL SELECT * FROM [away_scores] 
    ) 
    SELECT [Team], AVG([Score]) AS Avg_Score, SUM([Winner]) [TotalWins], [HomeOrAway] 
    FROM [average_points_score] 
    GROUP BY [Team], [HomeOrAway] 
    ORDER BY [Team];
END
GO

/* EXECUTE STORED PROCEDURE - SOCCER ANALYSIS - LAST 7 GAMES - TWO TEAMS */
EXEC [dbo].[SPSoccerRunningAverages] 
    @HomeTeam = 'Leeds United', 
    @AwayTeam = 'Arsenal', 
    @LeagueID = 1;
	
/* EXECUTE STORED PROCEDURE - SOCCER ANALYSIS - LAST N GAMES - TWO TEAMS */
EXEC [dbo].[SPSoccerRunningAverages] 
    @HomeTeam = 'Leeds United', 
    @AwayTeam = 'Arsenal', 
    @LeagueID = 1, 
    @NumberOfGames = 14;

===================================================================================================================================================================================
--DROP PROCEDURE [dbo].[SPSoccerLatestGames] 
/* STORED PROCEDURE - SOCCER ANALYSIS - RUNNING AVERAGE - LAST N GAMES - ONE TEAM */
USE [SportsAnalytics];
GO

CREATE PROCEDURE [dbo].[SPSoccerLatestGames] 
    @TeamName NVARCHAR(100), 
    @LeagueID INT, 
    @NumberOfGames INT = 7   -- Default to 7 if not provided
AS
BEGIN
    SET NOCOUNT ON;

    WITH [home_scores] AS
    ( 
        SELECT [Date], [Home] AS [Team], [HomeScore] AS [Score], CASE WHEN [Home] = [Winner] THEN 1 ELSE 0 END [Winner]  
        FROM [Soccer] WHERE [Home] = @TeamName AND [LeagueID] = @LeagueID
    ), 
    [away_scores] AS
    ( 
        SELECT [Date], [Away] AS [Team], [AwayScore] AS [Score], CASE WHEN [Away] = [Winner] THEN 1 ELSE 0 END [Winner] 
        FROM [Soccer] WHERE [Away] = @TeamName AND [LeagueID] = @LeagueID
    ), 
    [all_scores] AS
    ( 
        SELECT * FROM [home_scores] UNION ALL SELECT * FROM [away_scores] 
    ), 
    [latest_games_scores] AS 
    (
        SELECT TOP (@NumberOfGames) [Team], [Score], [Winner] FROM [all_scores] ORDER BY [Date] DESC
    )
    SELECT [Team], AVG([Score]) AS Avg_Score, SUM([Winner]) [TotalWins] 
    FROM latest_games_scores 
    GROUP BY [Team] 
    ORDER BY [Team];
END;
GO

/* EXECUTE STORED PROCEDURE - SOCCER ANALYSIS - LAST 7 GAMES - ONE TEAM */
EXEC [dbo].[SPSoccerLatestGames]  
    @TeamName = 'Arsenal', 
    @LeagueID = 1;
	
/* EXECUTE STORED PROCEDURE - LAST N GAMES - SOCCER ANALYSIS - ONE TEAM */
EXEC [dbo].[SPSoccerLatestGames] 
    @TeamName = 'Arsenal', 
    @LeagueID = 1, 
    @NumberOfGames = 14;