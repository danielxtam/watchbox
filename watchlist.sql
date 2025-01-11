PRAGMA foreign_keys=OFF;
BEGIN TRANSACTION;

DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS lists;
DROP TABLE IF EXISTS media;
DROP TABLE IF EXISTS actors;
DROP TABLE IF EXISTS watch_list_media;
DROP TABLE IF EXISTS media_actors;

CREATE TABLE users (
	user_id INTEGER PRIMARY KEY AUTOINCREMENT,
	name TEXT
	);
	  
CREATE TABLE lists (
	list_id INTEGER PRIMARY KEY AUTOINCREMENT,
	list_name TEXT NOT NULL,
	user_id INTEGER NOT NULL,
	FOREIGN KEY (user_id) REFERENCES users(user_id)
	);

CREATE TABLE media (
    media_id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    release_year INTEGER,
    duration TEXT
	);

CREATE TABLE actors (
    actor_id INTEGER PRIMARY KEY,
    actor_name TEXT NOT NULL
	);

CREATE TABLE watch_list_media (
    list_id INTEGER NOT NULL,
    media_id INTEGER NOT NULL,
    PRIMARY KEY (list_id, media_id),
    FOREIGN KEY (list_id) REFERENCES lists(list_id),
    FOREIGN KEY (media_id) REFERENCES media(media_id)
	);

CREATE TABLE media_actors (
    media_id INTEGER NOT NULL,
    actor_id INTEGER NOT NULL,
    PRIMARY KEY (media_id, actor_id),
    FOREIGN KEY (media_id) REFERENCES media(media_id),
    FOREIGN KEY (actor_id) REFERENCES actors(actor_id)
	);

INSERT INTO users (name) VALUES ('Louis');
INSERT INTO lists (list_name, user_id) VALUES ('favourites', 1);
INSERT INTO watch_list_media (list_id, media_id) VALUES (1, 10);
INSERT INTO watch_list_media (list_id, media_id) VALUES (1, 11);
INSERT INTO watch_list_media (list_id, media_id) VALUES (1, 12);

INSERT INTO media (media_id, title, release_year, duration) VALUES (1,'Wicked',2024,'2h 40m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (2,'Gladiator II',2024,'2h 28m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (3,'Moana 2',2024,'1h 40m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (4,'Gladiator',2000,'2h 35m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (5,'The Substance',2024,'2h 21m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (6,'Dear Santa',2024,'1h 47m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (7,'Red One',2024,'2h 3m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (8,'Deadpool & Wolverine',2024,'2h 8m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (9,'Conclave',2024,'2h');
INSERT INTO media (media_id, title, release_year, duration) VALUES (10,'The Merry Gentlemen',2024,'1h 27m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (11,'Alien: Romulus',2024,'1h 59m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (12,'Sonic the Hedgehog 3',2024,'1h 49m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (13,'Eden',2024,'2h');
INSERT INTO media (media_id, title, release_year, duration) VALUES (14,'Our Little Secret',2024,'1h 41m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (15,'Hot Frosty',2024,'1h 32m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (16,'Twisters',2024,'2h 2m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (17,'Heretic',2024,'1h 51m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (18,'Smile 2',2024,'2h 7m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (19,'Blitz',2024,'2h');
INSERT INTO media (media_id, title, release_year, duration) VALUES (20,'Spellbound',2024,'1h 49m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (21,'The Wizard of Oz',1939,'1h 42m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (22,'Nosferatu',2024,'2h 13m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (23,'We Live in Time',2024,'1h 48m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (24,'Anora',2024,'2h 19m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (25,'National Lampoon''s Christmas Vacation',1989,'1h 37m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (26,'Elevation',2024,'1h 31m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (27,'The Wild Robot',2024,'1h 42m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (28,'Planes, Trains & Automobiles',1987,'1h 33m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (29,'Joy',2024,'1h 55m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (30,'My Old Ass',2024,'1h 29m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (31,'Moana',2016,'1h 47m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (32,'Here',2024,'1h 44m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (33,'The Piano Lesson',2024,'2h 5m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (34,'Venom: The Last Dance',2024,'1h 50m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (35,'Terrifier 3',2024,'2h 5m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (36,'Nutcrackers',2024,'1h 44m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (37,'Elf',2003,'1h 37m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (38,'Home Alone',1990,'1h 43m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (39,'Love Actually',2003,'2h 15m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (41,'Oz the Great and Powerful',2013,'2h 10m');
INSERT INTO media (media_id, title, release_year, duration) VALUES (42,'Dune: Part Two',2024,'2h 46m');

INSERT INTO actors (actor_id, actor_name) VALUES (1,'Cynthia Erivo');
INSERT INTO actors (actor_id, actor_name) VALUES (2,'Ariana Grande');
INSERT INTO actors (actor_id, actor_name) VALUES (3,'Jeff Goldblum');
INSERT INTO actors (actor_id, actor_name) VALUES (4,'Paul Mescal');
INSERT INTO actors (actor_id, actor_name) VALUES (5,'Denzel Washington');
INSERT INTO actors (actor_id, actor_name) VALUES (6,'Pedro Pascal');
INSERT INTO actors (actor_id, actor_name) VALUES (7,'Auli''i Cravalho');
INSERT INTO actors (actor_id, actor_name) VALUES (8,'Dwayne Johnson');
INSERT INTO actors (actor_id, actor_name) VALUES (9,'Hualalai Chung');
INSERT INTO actors (actor_id, actor_name) VALUES (10,'Russell Crowe');
INSERT INTO actors (actor_id, actor_name) VALUES (11,'Joaquin Phoenix');
INSERT INTO actors (actor_id, actor_name) VALUES (12,'Connie Nielsen');
INSERT INTO actors (actor_id, actor_name) VALUES (13,'Demi Moore');
INSERT INTO actors (actor_id, actor_name) VALUES (14,'Margaret Qualley');
INSERT INTO actors (actor_id, actor_name) VALUES (15,'Dennis Quaid');
INSERT INTO actors (actor_id, actor_name) VALUES (16,'Jack Black');
INSERT INTO actors (actor_id, actor_name) VALUES (17,'Robert Timothy Smith');
INSERT INTO actors (actor_id, actor_name) VALUES (18,'Keegan-Michael Key');
INSERT INTO actors (actor_id, actor_name) VALUES (19,'Chris Evans');
INSERT INTO actors (actor_id, actor_name) VALUES (20,'Lucy Liu');
INSERT INTO actors (actor_id, actor_name) VALUES (21,'Ryan Reynolds');
INSERT INTO actors (actor_id, actor_name) VALUES (22,'Hugh Jackman');
INSERT INTO actors (actor_id, actor_name) VALUES (23,'Emma Corrin');
INSERT INTO actors (actor_id, actor_name) VALUES (24,'Ralph Fiennes');
INSERT INTO actors (actor_id, actor_name) VALUES (25,'Stanley Tucci');
INSERT INTO actors (actor_id, actor_name) VALUES (26,'John Lithgow');
INSERT INTO actors (actor_id, actor_name) VALUES (27,'Britt Robertson');
INSERT INTO actors (actor_id, actor_name) VALUES (28,'Chad Michael Murray');
INSERT INTO actors (actor_id, actor_name) VALUES (29,'Marla Sokoloff');
INSERT INTO actors (actor_id, actor_name) VALUES (30,'Cailee Spaeny');
INSERT INTO actors (actor_id, actor_name) VALUES (31,'David Jonsson');
INSERT INTO actors (actor_id, actor_name) VALUES (32,'Archie Renaux');
INSERT INTO actors (actor_id, actor_name) VALUES (33,'Ben Schwartz');
INSERT INTO actors (actor_id, actor_name) VALUES (34,'Colleen O''Shaughnessey');
INSERT INTO actors (actor_id, actor_name) VALUES (35,'Idris Elba');
INSERT INTO actors (actor_id, actor_name) VALUES (36,'Jude Law');
INSERT INTO actors (actor_id, actor_name) VALUES (37,'Ana de Armas');
INSERT INTO actors (actor_id, actor_name) VALUES (38,'Vanessa Kirby');
INSERT INTO actors (actor_id, actor_name) VALUES (39,'Lindsay Lohan');
INSERT INTO actors (actor_id, actor_name) VALUES (40,'Ian Harding');
INSERT INTO actors (actor_id, actor_name) VALUES (41,'Kristin Chenoweth');
INSERT INTO actors (actor_id, actor_name) VALUES (42,'Lacey Chabert');
INSERT INTO actors (actor_id, actor_name) VALUES (43,'Dustin Milligan');
INSERT INTO actors (actor_id, actor_name) VALUES (44,'Craig Robinson');
INSERT INTO actors (actor_id, actor_name) VALUES (45,'Daisy Edgar-Jones');
INSERT INTO actors (actor_id, actor_name) VALUES (46,'Glen Powell');
INSERT INTO actors (actor_id, actor_name) VALUES (47,'Anthony Ramos');
INSERT INTO actors (actor_id, actor_name) VALUES (48,'Hugh Grant');
INSERT INTO actors (actor_id, actor_name) VALUES (49,'Sophie Thatcher');
INSERT INTO actors (actor_id, actor_name) VALUES (50,'Chloe East');
INSERT INTO actors (actor_id, actor_name) VALUES (51,'Naomi Scott');
INSERT INTO actors (actor_id, actor_name) VALUES (52,'Rosemarie DeWitt');
INSERT INTO actors (actor_id, actor_name) VALUES (53,'Lukas Gage');
INSERT INTO actors (actor_id, actor_name) VALUES (54,'Saoirse Ronan');
INSERT INTO actors (actor_id, actor_name) VALUES (55,'Harris Dickinson');
INSERT INTO actors (actor_id, actor_name) VALUES (56,'Benjamin Clémentine');
INSERT INTO actors (actor_id, actor_name) VALUES (57,'Rachel Zegler');
INSERT INTO actors (actor_id, actor_name) VALUES (58,'Jenifer Lewis');
INSERT INTO actors (actor_id, actor_name) VALUES (59,'Judy Garland');
INSERT INTO actors (actor_id, actor_name) VALUES (60,'Frank Morgan');
INSERT INTO actors (actor_id, actor_name) VALUES (61,'Ray Bolger');
INSERT INTO actors (actor_id, actor_name) VALUES (62,'Lily-Rose Depp');
INSERT INTO actors (actor_id, actor_name) VALUES (63,'Nicholas Hoult');
INSERT INTO actors (actor_id, actor_name) VALUES (64,'Bill Skarsgård');
INSERT INTO actors (actor_id, actor_name) VALUES (65,'Andrew Garfield');
INSERT INTO actors (actor_id, actor_name) VALUES (66,'Florence Pugh');
INSERT INTO actors (actor_id, actor_name) VALUES (67,'Grace Delaney');
INSERT INTO actors (actor_id, actor_name) VALUES (68,'Mikey Madison');
INSERT INTO actors (actor_id, actor_name) VALUES (69,'Paul Weissman');
INSERT INTO actors (actor_id, actor_name) VALUES (70,'Lindsey Normington');
INSERT INTO actors (actor_id, actor_name) VALUES (71,'Chevy Chase');
INSERT INTO actors (actor_id, actor_name) VALUES (72,'Beverly D''Angelo');
INSERT INTO actors (actor_id, actor_name) VALUES (73,'Juliette Lewis');
INSERT INTO actors (actor_id, actor_name) VALUES (74,'Anthony Mackie');
INSERT INTO actors (actor_id, actor_name) VALUES (75,'Morena Baccarin');
INSERT INTO actors (actor_id, actor_name) VALUES (76,'Maddie Hasson');
INSERT INTO actors (actor_id, actor_name) VALUES (77,'Lupita Nyong''o');
INSERT INTO actors (actor_id, actor_name) VALUES (78,'Kit Connor');
INSERT INTO actors (actor_id, actor_name) VALUES (79,'Steve Martin');
INSERT INTO actors (actor_id, actor_name) VALUES (80,'John Candy');
INSERT INTO actors (actor_id, actor_name) VALUES (81,'Laila Robins');
INSERT INTO actors (actor_id, actor_name) VALUES (82,'Thomasin McKenzie');
INSERT INTO actors (actor_id, actor_name) VALUES (83,'James Norton');
INSERT INTO actors (actor_id, actor_name) VALUES (84,'Bill Nighy');
INSERT INTO actors (actor_id, actor_name) VALUES (85,'Maisy Stella');
INSERT INTO actors (actor_id, actor_name) VALUES (86,'Aubrey Plaza');
INSERT INTO actors (actor_id, actor_name) VALUES (87,'Percy Hynes White');
INSERT INTO actors (actor_id, actor_name) VALUES (88,'Rachel House');
INSERT INTO actors (actor_id, actor_name) VALUES (89,'Tom Hanks');
INSERT INTO actors (actor_id, actor_name) VALUES (90,'Robin Wright');
INSERT INTO actors (actor_id, actor_name) VALUES (91,'Paul Bettany');
INSERT INTO actors (actor_id, actor_name) VALUES (92,'Samuel L. Jackson');
INSERT INTO actors (actor_id, actor_name) VALUES (93,'John David Washington');
INSERT INTO actors (actor_id, actor_name) VALUES (94,'Danielle Deadwyler');
INSERT INTO actors (actor_id, actor_name) VALUES (95,'Tom Hardy');
INSERT INTO actors (actor_id, actor_name) VALUES (96,'Chiwetel Ejiofor');
INSERT INTO actors (actor_id, actor_name) VALUES (97,'Juno Temple');
INSERT INTO actors (actor_id, actor_name) VALUES (98,'Lauren LaVera');
INSERT INTO actors (actor_id, actor_name) VALUES (99,'David Howard Thornton');
INSERT INTO actors (actor_id, actor_name) VALUES (100,'Antonella Rose');
INSERT INTO actors (actor_id, actor_name) VALUES (101,'Ben Stiller');
INSERT INTO actors (actor_id, actor_name) VALUES (102,'Homer Janson');
INSERT INTO actors (actor_id, actor_name) VALUES (103,'Ulysses Janson');
INSERT INTO actors (actor_id, actor_name) VALUES (104,'Will Ferrell');
INSERT INTO actors (actor_id, actor_name) VALUES (105,'James Caan');
INSERT INTO actors (actor_id, actor_name) VALUES (106,'Bob Newhart');
INSERT INTO actors (actor_id, actor_name) VALUES (107,'Macaulay Culkin');
INSERT INTO actors (actor_id, actor_name) VALUES (108,'Joe Pesci');
INSERT INTO actors (actor_id, actor_name) VALUES (109,'Daniel Stern');
INSERT INTO actors (actor_id, actor_name) VALUES (110,'Martine McCutcheon');
INSERT INTO actors (actor_id, actor_name) VALUES (111,'Liam Neeson');
INSERT INTO actors (actor_id, actor_name) VALUES (112,'James Franco');
INSERT INTO actors (actor_id, actor_name) VALUES (113,'Michelle Williams');
INSERT INTO actors (actor_id, actor_name) VALUES (114,'Rachel Weisz');
INSERT INTO actors (actor_id, actor_name) VALUES (115,'Timothee Chalamet');
INSERT INTO actors (actor_id, actor_name) VALUES (116,'Zendaya');
INSERT INTO actors (actor_id, actor_name) VALUES (117,'Rebecca Ferguson');


INSERT INTO media_actors (media_id, actor_id) VALUES (1,1);
INSERT INTO media_actors (media_id, actor_id) VALUES (1,2);
INSERT INTO media_actors (media_id, actor_id) VALUES (1,3);
INSERT INTO media_actors (media_id, actor_id) VALUES (2,4);
INSERT INTO media_actors (media_id, actor_id) VALUES (2,5);
INSERT INTO media_actors (media_id, actor_id) VALUES (2,6);
INSERT INTO media_actors (media_id, actor_id) VALUES (3,7);
INSERT INTO media_actors (media_id, actor_id) VALUES (3,8);
INSERT INTO media_actors (media_id, actor_id) VALUES (3,9);
INSERT INTO media_actors (media_id, actor_id) VALUES (4,10);
INSERT INTO media_actors (media_id, actor_id) VALUES (4,11);
INSERT INTO media_actors (media_id, actor_id) VALUES (4,12);
INSERT INTO media_actors (media_id, actor_id) VALUES (5,13);
INSERT INTO media_actors (media_id, actor_id) VALUES (5,14);
INSERT INTO media_actors (media_id, actor_id) VALUES (5,15);
INSERT INTO media_actors (media_id, actor_id) VALUES (6,16);
INSERT INTO media_actors (media_id, actor_id) VALUES (6,17);
INSERT INTO media_actors (media_id, actor_id) VALUES (6,18);
INSERT INTO media_actors (media_id, actor_id) VALUES (7,8);
INSERT INTO media_actors (media_id, actor_id) VALUES (7,19);
INSERT INTO media_actors (media_id, actor_id) VALUES (7,20);
INSERT INTO media_actors (media_id, actor_id) VALUES (8,21);
INSERT INTO media_actors (media_id, actor_id) VALUES (8,22);
INSERT INTO media_actors (media_id, actor_id) VALUES (8,23);
INSERT INTO media_actors (media_id, actor_id) VALUES (9,24);
INSERT INTO media_actors (media_id, actor_id) VALUES (9,25);
INSERT INTO media_actors (media_id, actor_id) VALUES (9,26);
INSERT INTO media_actors (media_id, actor_id) VALUES (10,27);
INSERT INTO media_actors (media_id, actor_id) VALUES (10,28);
INSERT INTO media_actors (media_id, actor_id) VALUES (10,29);
INSERT INTO media_actors (media_id, actor_id) VALUES (11,30);
INSERT INTO media_actors (media_id, actor_id) VALUES (11,31);
INSERT INTO media_actors (media_id, actor_id) VALUES (11,32);
INSERT INTO media_actors (media_id, actor_id) VALUES (12,33);
INSERT INTO media_actors (media_id, actor_id) VALUES (12,34);
INSERT INTO media_actors (media_id, actor_id) VALUES (12,35);
INSERT INTO media_actors (media_id, actor_id) VALUES (13,36);
INSERT INTO media_actors (media_id, actor_id) VALUES (13,37);
INSERT INTO media_actors (media_id, actor_id) VALUES (13,38);
INSERT INTO media_actors (media_id, actor_id) VALUES (14,39);
INSERT INTO media_actors (media_id, actor_id) VALUES (14,40);
INSERT INTO media_actors (media_id, actor_id) VALUES (14,41);
INSERT INTO media_actors (media_id, actor_id) VALUES (15,42);
INSERT INTO media_actors (media_id, actor_id) VALUES (15,43);
INSERT INTO media_actors (media_id, actor_id) VALUES (15,44);
INSERT INTO media_actors (media_id, actor_id) VALUES (16,45);
INSERT INTO media_actors (media_id, actor_id) VALUES (16,46);
INSERT INTO media_actors (media_id, actor_id) VALUES (16,47);
INSERT INTO media_actors (media_id, actor_id) VALUES (17,48);
INSERT INTO media_actors (media_id, actor_id) VALUES (17,49);
INSERT INTO media_actors (media_id, actor_id) VALUES (17,50);
INSERT INTO media_actors (media_id, actor_id) VALUES (18,51);
INSERT INTO media_actors (media_id, actor_id) VALUES (18,52);
INSERT INTO media_actors (media_id, actor_id) VALUES (18,53);
INSERT INTO media_actors (media_id, actor_id) VALUES (19,54);
INSERT INTO media_actors (media_id, actor_id) VALUES (19,55);
INSERT INTO media_actors (media_id, actor_id) VALUES (19,56);
INSERT INTO media_actors (media_id, actor_id) VALUES (20,57);
INSERT INTO media_actors (media_id, actor_id) VALUES (20,26);
INSERT INTO media_actors (media_id, actor_id) VALUES (20,58);
INSERT INTO media_actors (media_id, actor_id) VALUES (21,59);
INSERT INTO media_actors (media_id, actor_id) VALUES (21,60);
INSERT INTO media_actors (media_id, actor_id) VALUES (21,61);
INSERT INTO media_actors (media_id, actor_id) VALUES (22,62);
INSERT INTO media_actors (media_id, actor_id) VALUES (22,63);
INSERT INTO media_actors (media_id, actor_id) VALUES (22,64);
INSERT INTO media_actors (media_id, actor_id) VALUES (23,65);
INSERT INTO media_actors (media_id, actor_id) VALUES (23,66);
INSERT INTO media_actors (media_id, actor_id) VALUES (23,67);
INSERT INTO media_actors (media_id, actor_id) VALUES (24,68);
INSERT INTO media_actors (media_id, actor_id) VALUES (24,69);
INSERT INTO media_actors (media_id, actor_id) VALUES (24,70);
INSERT INTO media_actors (media_id, actor_id) VALUES (25,71);
INSERT INTO media_actors (media_id, actor_id) VALUES (25,72);
INSERT INTO media_actors (media_id, actor_id) VALUES (25,73);
INSERT INTO media_actors (media_id, actor_id) VALUES (26,74);
INSERT INTO media_actors (media_id, actor_id) VALUES (26,75);
INSERT INTO media_actors (media_id, actor_id) VALUES (26,76);
INSERT INTO media_actors (media_id, actor_id) VALUES (27,77);
INSERT INTO media_actors (media_id, actor_id) VALUES (27,6);
INSERT INTO media_actors (media_id, actor_id) VALUES (27,78);
INSERT INTO media_actors (media_id, actor_id) VALUES (28,79);
INSERT INTO media_actors (media_id, actor_id) VALUES (28,80);
INSERT INTO media_actors (media_id, actor_id) VALUES (28,81);
INSERT INTO media_actors (media_id, actor_id) VALUES (29,82);
INSERT INTO media_actors (media_id, actor_id) VALUES (29,83);
INSERT INTO media_actors (media_id, actor_id) VALUES (29,84);
INSERT INTO media_actors (media_id, actor_id) VALUES (30,85);
INSERT INTO media_actors (media_id, actor_id) VALUES (30,86);
INSERT INTO media_actors (media_id, actor_id) VALUES (30,87);
INSERT INTO media_actors (media_id, actor_id) VALUES (31,7);
INSERT INTO media_actors (media_id, actor_id) VALUES (31,8);
INSERT INTO media_actors (media_id, actor_id) VALUES (31,88);
INSERT INTO media_actors (media_id, actor_id) VALUES (32,89);
INSERT INTO media_actors (media_id, actor_id) VALUES (32,90);
INSERT INTO media_actors (media_id, actor_id) VALUES (32,91);
INSERT INTO media_actors (media_id, actor_id) VALUES (33,92);
INSERT INTO media_actors (media_id, actor_id) VALUES (33,93);
INSERT INTO media_actors (media_id, actor_id) VALUES (33,94);
INSERT INTO media_actors (media_id, actor_id) VALUES (34,95);
INSERT INTO media_actors (media_id, actor_id) VALUES (34,96);
INSERT INTO media_actors (media_id, actor_id) VALUES (34,97);
INSERT INTO media_actors (media_id, actor_id) VALUES (35,98);
INSERT INTO media_actors (media_id, actor_id) VALUES (35,99);
INSERT INTO media_actors (media_id, actor_id) VALUES (35,100);
INSERT INTO media_actors (media_id, actor_id) VALUES (36,101);
INSERT INTO media_actors (media_id, actor_id) VALUES (36,102);
INSERT INTO media_actors (media_id, actor_id) VALUES (36,103);
INSERT INTO media_actors (media_id, actor_id) VALUES (37,104);
INSERT INTO media_actors (media_id, actor_id) VALUES (37,105);
INSERT INTO media_actors (media_id, actor_id) VALUES (37,106);
INSERT INTO media_actors (media_id, actor_id) VALUES (38,48);
INSERT INTO media_actors (media_id, actor_id) VALUES (38,107);
INSERT INTO media_actors (media_id, actor_id) VALUES (38,108);
INSERT INTO media_actors (media_id, actor_id) VALUES (39,109);
INSERT INTO media_actors (media_id, actor_id) VALUES (39,110);
INSERT INTO media_actors (media_id, actor_id) VALUES (39,111);
INSERT INTO media_actors (media_id, actor_id) VALUES (40,112);
INSERT INTO media_actors (media_id, actor_id) VALUES (40,113);
INSERT INTO media_actors (media_id, actor_id) VALUES (40,114);
INSERT INTO media_actors (media_id, actor_id) VALUES (41,115);
INSERT INTO media_actors (media_id, actor_id) VALUES (42,116);
INSERT INTO media_actors (media_id, actor_id) VALUES (43,117);


COMMIT;


