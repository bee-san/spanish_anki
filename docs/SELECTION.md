# Vocabulary selection record

Generated from `data/curriculum/plan.tsv` (the selected, ordered headwords), `data/curriculum/exclusions.yaml` (reasons) and `data/frequency/lemma-candidates.tsv` (evidence).

## How entries were chosen

1. Word-form counts from FrequencyWords (OpenSubtitles 2018, es_50k) and wordfreq 3.1.1 were grouped by lemma using English Wiktionary inflection data (kaikki.org), splitting ambiguous forms by evidence.
2. Candidates were ranked by the geometric mean of the two sources (per million words).
3. Headwords were curated by hand: names, transcription noise, vulgarity and Spain-only words removed; forms grouped under their lemma; everyday vocabulary (food, home, body, weather, transport, days, months) added where subtitles under-represent it; Mexican/Latin American choices preferred.
4. Teaching order: a curated introduction (1–100), then everyday comprehension (101–500), then broader recognition (501–1500), frequency-informed but adjusted for usefulness and sentence dependencies.

## Counting rules

- One entry per lexeme: plurals, gender forms and conjugations belong to their headword (*niño* covers *niña*, *querer* covers *quiero*).
- Personal and neuter pronouns are separate entries by person/number (*él*, *ella*, *ellos*, *esto*, *eso*), because they are distinct, very frequent words; their gender pairs share an entry (*ellos/ellas*, *nosotros/nosotras*).
- Reflexive verbs and lexicalised expressions are entries only when they carry a distinct meaning; all are listed below so the 1,500 count stays transparent.

## Reflexive verbs and expressions counted as entries (63)

por favor (#5), llamarse (#28), nos vemos (#86), por qué (#96), lo siento (#100), quedarse (#144), así que (#154), irse (#191), de nada (#199), tal vez (#319), a veces (#320), otra vez (#321), de acuerdo (#322), tener que (#324), hay que (#325), sentarse (#334), levantarse (#335), acostarse (#336), despertarse (#337), acordarse (#352), preocuparse (#470), casarse (#472), divertirse (#474), equivocarse (#476), o sea (#514), convertirse (#539), a pesar de (#555), callarse (#558), ni siquiera (#581), acercarse (#588), enterarse (#651), vestirse (#693), vale la pena (#702), encargarse (#711), costar trabajo (#736), despedirse (#806), alejarse (#811), dedicarse (#820), fijarse (#870), calmarse (#890), enamorarse (#938), mudarse (#962), fin de semana (#1057), quejarse (#1062), a lo mejor (#1075), acostumbrarse (#1118), relajarse (#1201), por supuesto (#1274), sin embargo (#1293), darse cuenta (#1299), por eso (#1305), qué tal (#1312), de repente (#1318), de hecho (#1330), en serio (#1338), sobre todo (#1350), acerca de (#1356), por lo menos (#1366), más o menos (#1378), todo el mundo (#1390), hace (#1425), bañarse (#1460), apurarse (#1473)

## Entries outside the top 2,500 frequency candidates (38)

Included for everyday usefulness (topics under-represented in subtitles) or Latin American usage:

fruta (#241, rank 2941), sed (#256, rank 3476), platicar (#389, rank 28259), ahorita (#390, rank 16779), farmacia (#1029, rank 3673), jugo (#1065, rank 2946), frijol (#1079, rank 5191), tortilla (#1090, rank 5439), pluma (#1136, rank 2991), sopa (#1156, rank 2578), pescado (#1168, rank 4687), emocionado (#1225, rank 4586), picante (#1242, rank 4438), aburrido (#1272, rank 2926), refresco (#1292, rank 4956), tenedor (#1321, rank 5392), pantalón (#1325, rank 3234), enojado (#1327, rank 5921), cuchara (#1335, rank 4721), vestido (#1342, rank 2627), boleto (#1346, rank 2653), verdura (#1362, rank 3902), otoño (#1363, rank 3072), helado (#1382, rank 2832), muerto (#1400, rank 2501), lentes (#1414, rank 4647), señorita (#1423, rank 3889), jabón (#1427, rank 4002), limpio (#1439, rank 2657), cuento (#1445, rank 2687), mascota (#1447, rank 2654), fiebre (#1489, rank 2565), pasaporte (#1490, rank 2566), guitarra (#1491, rank 2535), pastilla (#1497, rank 2537), serpiente (#1498, rank 2572), conejo (#1499, rank 2575), desconocido (#1500, rank 2601)

## Top-2,000 candidates not included, by reason

### lower priority at the 1,500-entry cut-off (482)

partir (204), cuanto (219), mas (239), asegurar (254), ante (262), formar (337), dicho (344), atacar (419), oficial (437), auto (439), informar (441), personal (448), tras (456), nacional (460), referir (493), gracia (496), temer (525), dirigir (529), cargo (531), quizá (556), investigación (571), basar (583), dama (594), santo (597), elección (611), puesto (623), marchar (640), artículo (650), agente (651), objetivo (660), red (670), capitán (679), ejército (683), retirar (702), aun (703), local (711), militar (724), club (726), nombrar (733), posición (735), fuente (759), forzar (769), don (778), operación (781), unidad (788), iniciar (790), interior (794), área (799), emplear (803), afectar (804), avanzar (807), indio (821), cometer (822), cabo (824), juicio (825), chino (832), golpear (835), registrar (845), contener (853), mundial (858), acto (862), montar (870), ciento (891), declarar (892), defensa (893), honor (896), superior (906), basta (915), central (923), código (924), civil (926), propiedad (939), relacionar (944), ciudadano (947), cuyo (954), guardia (967), material (974), voto (979), bello (980), autoridad (993), tender (996), ex (1000), liberar (1004), campaña (1010), organización (1015), atrapar (1019), venta (1021), investigar (1026), técnico (1029), nación (1033), aspecto (1039), responsabilidad (1040), regla (1042), acceso (1043), permanecer (1044), máquina (1045), admitir (1047), grado (1048), personaje (1050), anunciar (1051), puro (1055), navidad (1056), científico (1066), hallar (1071), freír (1072), batalla (1075), intención (1076), prisión (1094), ruso (1099), absoluto (1101), prensa (1102), archivo (1103), girar (1108), conocimiento (1111), adelantar (1113), identificar (1120), término (1124), título (1126), apuntar (1129), declaración (1131), sostener (1133), recurso (1134), nave (1135), colocar (1136), eliminar (1138), capital (1139), teoría (1141), apartar (1146), asumir (1160), provocar (1161), condenar (1163), máximo (1166), instituto (1168), pista (1171), vía (1173), pretender (1186), puerto (1190), locura (1192), disponer (1199), arrestar (1200), citar (1205), comercial (1206), versión (1207), conectar (1208), rosa (1209), discurso (1211), particular (1213), económico (1214), disco (1216), comprobar (1217), inmediato (1222), requerir (1223), rendir (1226), imponer (1228), cercano (1232), porqué (1235), protección (1240), población (1252), exterior (1255), autor (1262), visión (1263), doble (1264), cadena (1267), crítico (1271), culpable (1272), producción (1273), soldado (1274), acaso (1276), registro (1278), crisis (1281), vencer (1282), atrever (1284), criminal (1286), inmediatamente (1287), capacidad (1288), amo (1290), charlar (1291), perseguir (1292), importancia (1293), héroe (1295), escritor (1297), gas (1298), programar (1299), consecuencia (1300), judío (1302), socio (1303), reservar (1305), belleza (1306), determinar (1307), oferta (1309), periodista (1315), señalar (1318), rodear (1319), adulto (1323), análisis (1326), definitivamente (1328), motor (1329), delito (1333), trasero (1335), denunciar (1336), candidato (1337), detallar (1341), contactar (1344), búsqueda (1349), corriente (1350), príncipe (1352), evidencia (1354), territorio (1357), sector (1358), plantar (1369), solicitar (1371), escenario (1372), interno (1373), generación (1377), diseñar (1378), sección (1382), elemento (1387), gobernar (1396), absolutamente (1397), estadounidense (1401), universo (1404), reportar (1423), revolución (1425), conexión (1427), unión (1432), beneficio (1436), involucrar (1437), presencia (1444), ruta (1448), sesión (1451), laboratorio (1452), capturar (1458), aplicar (1462), cruz (1469), espectáculo (1473), lucir (1474), preso (1477), sabio (1478), poseer (1480), rodar (1483), cabello (1486), religioso (1488), plano (1489), demonio (1495), japonés (1496), competencia (1498), torre (1500), terreno (1504), campeón (1510), demandar (1511), alimentar (1517), distrito (1523), limitar (1526), explotar (1527), generar (1533), república (1537), inteligencia (1538), oeste (1540), clásico (1542), clavar (1545), industria (1551), sujeto (1553), italiano (1554), europeo (1555), extra (1559), palacio (1561), identidad (1563), agencia (1566), adecuado (1574), exponer (1582), experimentar (1584), salón (1587), cáncer (1591), atraer (1597), conferencia (1601), conjunto (1604), concentrar (1609), británico (1612), representante (1613), materia (1614), embarazar (1616), operar (1621), bola (1627), conciencia (1629), histórico (1630), comprometer (1638), humanidad (1639), extender (1644), titular (1646), cinta (1647), audiencia (1648), garantizar (1649), moral (1650), afirmar (1651), ala (1654), prisionero (1662), activar (1663), comportamiento (1665), arriesgar (1667), botar (1668), función (1669), emocionar (1671), financiero (1672), estrategia (1676), administración (1678), amante (1679), suficientemente (1680), estrellar (1683), castillo (1685), asociación (1695), plazo (1697), complejo (1703), espada (1706), independiente (1708), división (1712), combatir (1715), implicar (1717), concepto (1719), llamar al pan, pan, y al vino, vino (1722), fotografía (1723), perfil (1724), actuación (1725), entrenador (1727), mental (1729), conflicto (1730), inversión (1732), derrotar (1733), bolsillo (1734), magia (1735), oponer (1736), conservar (1739), gloria (1742), electrónico (1745), cable (1746), gasto (1748), década (1749), precisamente (1750), guerrero (1751), analizar (1752), referencia (1753), concurso (1760), presentación (1765), conductor (1768), patrón (1769), procedimiento (1770), tropa (1771), superficie (1772), formación (1774), tercera (1775), mina (1777), franco (1778), recorrer (1779), resistir (1782), esclavo (1785), capítulo (1786), truco (1787), femenino (1788), lenguaje (1789), bendecir (1790), monstruo (1795), virgen (1796), dolar (1797), consumir (1801), masa (1802), vistazo (1803), cristiano (1804), menor (1805), trasladar (1806), religión (1807), onda (1809), círculo (1811), edición (1812), roca (1813), atractivo (1814), festival (1815), solucionar (1817), atravesar (1819), genio (1821), institución (1822), activo (1823), salvaje (1824), aéreo (1825), raza (1828), productor (1832), ejecutivo (1834), período (1835), palo (1837), estatal (1838), cazar (1840), entrenamiento (1841), adoptar (1842), pato (1847), desnudo (1848), impresión (1849), ajustar (1850), creación (1851), episodio (1852), provincia (1853), van (1854), comentar (1855), asistente (1856), resistencia (1858), transportar (1859), etapa (1864), violento (1865), fracasar (1866), muro (1870), anteriormente (1871), frecuencia (1873), elevar (1878), alimento (1879), mediante (1880), específico (1883), estructura (1885), existencia (1889), acceder (1892), definir (1893), personalidad (1894), eléctrico (1895), sangrar (1897), villa (1898), corresponder (1899), helar (1900), sumar (1901), ejecutar (1902), cristo (1906), breve (1907), detective (1909), nuevamente (1910), sagrado (1912), burlar (1913), presupuesto (1915), latir (1917), procesar (1918), raíz (1919), digital (1920), tradicional (1923), tono (1926), campamento (1927), deshacer (1928), extraordinario (1931), arrastrar (1932), universitario (1935), químico (1936), proporcionar (1937), infantil (1938), negociar (1939), coincidir (1940), instalar (1941), protestar (1943), figura (1949), facultad (1950), continuación (1951), taller (1953), agujero (1955), bravo (1957), personalmente (1958), católico (1959), descargar (1960), instrucción (1964), destacar (1965), nacimiento (1966), musical (1967), santa (1969), publicidad (1971), amplio (1972), adorar (1973), atar (1975), interpretar (1976), argentino (1977), reciente (1978), democracia (1979), alianza (1980), conceder (1982), secundario (1983), propietario (1984), transformar (1985), metal (1987), aparentemente (1990), influencia (1994), juventud (1995), invertir (1997)

### artefact of ambiguous word forms (not a real frequent lemma) (49)

unir (168), parir (194), elle (197), coser (268), unx (356), armar (387), librar (389), seriar (549), mesar (559), perar (600), mediar (612), chique (661), chicx (662), seer (861), amigx (886), amigue (887), asir (935), largar (1022), logar (1032), solar (1073), escolar (1074), xadre (1121), mamar (1189), centrar (1201), hije (1204), penar (1285), soldar (1294), tenia (1360), noticiar (1362), idear (1375), colar (1380), portar (1392), temar (1420), puntar (1457), destinar (1461), salar (1525), cuadrar (1544), romo (1546), normar (1547), bordar (1581), piar (1588), rever (1624), papar (1763), miar (1800), morar (1810), listar (1820), especiar (1875), californio (1914), ultimar (1945)

### proper name, letter name or interjection noise (31)

e (208), oh (332), ah (390), ve (421), san (450), eh (466), do (783), ay (901), maría (953), hey (1091), u (1106), ma (1155), web (1188), to (1215), tv (1280), x (1320), show (1342), uh (1603), re (1673), luis (1674), japón (1684), r (1693), rock (1755), bob (1843), brasil (1867), man (1903), miguel (1904), super (1905), luca (1963), tony (1968), ja (1998)

### military, legal or political title (low everyday value) (17)

ministro (842), fiscal (1078), tribunal (1122), federal (1142), alcalde (1219), comandante (1249), coronel (1270), teniente (1347), gobernador (1402), comisión (1446), reino (1549), congreso (1578), ministerio (1583), senador (1633), comité (1675), conde (1952), majestad (1981)

### sexual or violent content not needed at beginner level (16)

asesinar (646), sexo (686), asesinato (764), sexual (1036), bomba (1180), gay (1183), asesino (1229), violar (1443), drogar (1501), droga (1535), secuestrar (1564), terrorista (1780), cadáver (1792), pistola (1798), suicidar (1874), bala (1887)

### vulgar or offensive (not suitable for a calm beginner deck) (14)

mierda (242), joder (504), puta (680), puto (772), maldito (811), idiota (829), culo (890), estúpido (914), carajo (1041), cagar (1243), maldecir (1507), coño (1558), imbécil (1886), cabrón (1908)

### part of a multiword expression entry instead (11)

hecho (146), acuerdo (180), pesar (368), siquiera (445), través (463), embargo (473), respecto (744), menudo (1081), acerca (1084), repente (1552), supuesto (1846)

### Spain-only usage (the deck uses Mexican / Latin American forms) (11)

vos (223), os (363), coche (547), coger (582), conducir (752), vuestro (850), vosotros (1067), móvil (1311), apartamento (1606), vale (1988), enfadar (1999)

### grouped under primero (2)

primer (226), primera (436)

### grouped under el / lo (2)

los (403), las (469)

### grouped under de + el (contraction) (1)

del (21)

### grouped under a + el (contraction) (1)

al (29)

### grouped under el (article) / lo (pronoun) (1)

la (48)

### grouped under este (1)

éste (112)

### grouped under ese (1)

ése (114)

### grouped under aquel (1)

aquél (115)

### grouped under grande (1)

gran (127)

### grouped under bueno (1)

buen (174)

### grouped under cualquiera (1)

cualquier (188)

### grouped under casarse (1)

casar (192)

### grouped under alguno (1)

algún (270)

### grouped under preocuparse (1)

preocupar (310)

### grouped under sentarse (1)

sentar (316)

### grouped under ellos (1)

ellas (321)

### grouped under convertirse (1)

convertir (323)

### grouped under señor (el señor · la señora) (1)

señora (327)

### grouped under niño (1)

niña (336)

### grouped under un (1)

una (343)

### grouped under callarse (1)

callar (372)

### grouped under hijo (1)

hija (379)

### grouped under acordarse (1)

acordar (440)

### grouped under levantarse (1)

levantar (447)

### grouped under ocupado (1)

ocupar (452)

### grouped under acercarse (1)

acercar (457)

### grouped under esposo (1)

esposa (472)

### grouped under ser (1)

era (543)

### grouped under hermano (1)

hermana (552)

### grouped under despertarse (1)

despertar (576)

### grouped under enterarse (1)

enterar (589)

### grouped under vestirse (1)

vestir (657)

### grouped under encargarse (1)

encargar (685)

### grouped under equivocarse (1)

equivocar (687)

### grouped under alegrarse (1)

alegrar (697)

### grouped under haber (1)

he (727)

### grouped under divertirse (1)

divertir (776)

### grouped under dato (1)

datos (833)

### grouped under decir / dar (1)

di (834)

### grouped under despedirse (1)

despedir (838)

### grouped under alejarse (1)

alejar (851)

### grouped under ir (1)

vamos (857)

### grouped under dedicarse (1)

dedicar (866)

### grouped under fijarse (1)

fijar (940)

### grouped under abuelo (1)

abuela (948)

### grouped under calmarse (1)

calmar (966)

### grouped under dios (1)

diosa (1014)

### grouped under enamorarse (1)

enamorar (1035)

### grouped under le (1)

les (1116)

### grouped under ninguno (1)

ningún (1125)

### grouped under tercero (1)

tercer (1245)

### grouped under cansado (1)

cansar (1247)

### grouped under su (1)

sus (1257)

### grouped under enojado (1)

enojar (1266)

### grouped under mudarse (1)

mudar (1269)

### grouped under quejarse (1)

quejar (1313)

### grouped under acostarse (1)

acostar (1314)

### grouped under nuevo (1)

nueva (1339)

### grouped under acostumbrarse (1)

acostumbrar (1430)

### grouped under herir (past participle) (1)

herido (1441)

### grouped under viejo (1)

vieja (1456)

### grouped under izquierda (adjective form) (1)

izquierdo (1475)

### grouped under saber (1)

sé (1605)

### grouped under relajarse (1)

relajar (1618)

### grouped under chico (1)

chica (1642)

### grouped under mirar (1)

mira (1740)

### grouped under flor (1)

flores (1764)

### grouped under tío (1)

tía (1784)

### grouped under aburrido (1)

aburrir (1844)

### grouped under novio (1)

novia (1863)

### grouped under actor (el actor · la actriz) (1)

actriz (1974)
