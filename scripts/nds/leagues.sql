--create leagues table:
use SportsAnalytics
go

--drop foreign keys if exists:
if exists
  (select * from sys.foreign_keys
   where name = 'FKSoccerLeague'
   and parent_object_id = object_id('Soccer'))
alter table Soccer
  drop constraint FKSoccerLeague
go

--drop and create table if exists:
if exists 
  (select * from sys.tables
   where name = 'Leagues')
drop table Leagues
go

create table Leagues
(
	Id         int not null identity(1,1),
	[League]   varchar(50) not null,
  [Code]     varchar(25) not null

constraint PkIdLeagues primary key clustered(Id)
)
go

--re-create foreign keys:
if exists
  (select * from sys.tables
   where name = 'Soccer')
alter table Soccer
  add constraint FKSoccerLeague
  foreign key(League)
  references Leagues(Id)
go

--INSERT INTO [SportsAnalytics].[dbo].[Leagues] VALUES ('Premier League', 'eng.1'), ('Championship', 'eng.2'), ('La Liga', 'esp.1'), ('Ligue 1', 'fra.1'), ('Bundesliga', 'ger.1'), ('Serie A', 'ita.1'), ('Champions League', 'uefa.champions'), ('Europa League', 'uefa.europa'), ('MLS', 'usa.1');