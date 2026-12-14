Mi a Deployment szerepe?
Leirja, milyen podokat es hany darabot akarunk futtatni. A ReplicaSeteket kezeli, es frissiteskor fokozatosan csereli le a regi podokat.

Mi a ReplicaSet szerepe?
Figyeli, hogy mindig annyi pod fusson, amennyit a Deployment kert. Ha egy pod eltunik, ujat indit.

Mi a Service szerepe?
Allando nevet es cimet ad a podoknak, es elosztja kozottuk a kereseket. Igy nem kell tudni az egyes podok IP-cimet.

Miert nem romlik el az alkalmazas, ha torlunk egy podot?
Mert a ReplicaSet azonnal uj podot indit helyette, a Service pedig addig a tobbi podnak kuldi a kereseket.

Mi tortenik a HPA replikaszammal, ha torlunk egy Python podot?
Nem valtozik. A HPA altal beallitott darabszamot a ReplicaSet visszaallitja egy uj pod inditasaval.
