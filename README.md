# Kubernetes házi feladat

Neptun-kód (névtér): ibxds0

## 1. Az alkalmazás

Egy egyszerű kétrétegű webalkalmazás Kubernetesen:

- **nginx-frontend**: kiszolgál egy HTML oldalt, és továbbítja az /api/... és /health kéréseket a Python backendnek.
- **python-backend**: Flask alkalmazás, végpontjai: /api/message, /api/info, /api/compute, /health.
- **python-load-generator**: ugyanaz a Python image, csak APP_MODE=load-generator beállítással. Folyamatosan hívja a /api/compute végpontot, hogy terhelje a backendet.
- **python-hpa**: a terheléstől függően 2 és 5 között állítja a backend podok számát.

## 2. Architektúra

```
Böngésző
   |
   v
nginx-frontend   (NodePort, 30777)
   |
   v
python-backend   (ClusterIP, 8765)  <-- HPA: 2-5 pod
   ^
   |
python-load-generator
```

Az Nginx és a terhelésgenerátor is a python-backend Service nevén éri el a backendet. Minden az ibxds0 névtérben fut.

## 3. Docker image

Az image-et a GitHub Actions építi (.github/workflows/build-image.yml), mert a gépemen nincs Docker. Egy v1.0 tag feltöltése után elkészül a ghcr.io/vargageri05/python-homework:1.0 image.

```bash
git tag v1.0
git push origin v1.0
```

Docker-rel helyben így lehetne:

```bash
docker build -t python-homework:1.0 ./python-app
```

## 4. Telepítés YAML fájlokkal

```bash
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/
kubectl get all -n ibxds0
```

A frontend elérése: http://NODE-IP:30777

## 5. Terhelésgenerálás

A beállítások a load-generator-config ConfigMapban vannak:

- BACKEND_URL: a backend címe (http://python-backend:8765)
- REQUEST_INTERVAL: hány másodpercet vár két kérés-csomag között
- COMPUTE_DURATION: meddig számoljon egy kérés (másodperc)
- CONCURRENT_REQUESTS: hány kérést küld egyszerre

A ConfigMap módosítása után a terhelésgenerátort újra kell indítani, különben a régi értékekkel fut tovább:

```bash
kubectl apply -f k8s/load-generator-configmap.yaml
kubectl rollout restart deployment/python-load-generator -n ibxds0
```

## 6. Erőforrás-kezelés
Request / limit formátumban: 

Python backend: CPU 100m / 500m, memória 128Mi / 256Mi

Nginx: CPU 50m / 250m, memória 64Mi / 128Mi

Terhelésgenerátor: CPU 50m / 200m, memória 64Mi / 128Mi


1. **CPU request és limit különbsége:** a request az a mennyiség, amit a Kubernetes biztosan lefoglal a podnak, a limit pedig a felső határ.
2. **Ha egy konténer több CPU-t akar a limitnél:** lelassul (throttling), de nem áll le.
3. **Ha túllépi a memórialimitet:** leállítják (OOMKilled), és újraindul.
4. **Miért fontos a CPU request a HPA-nak:** a HPA a kihasználtságot a requesthez képest számolja, request nélkül nem tud skálázni.
5. **Melyik komponens használja a legtöbb CPU-t magas terhelésnél:** a python-backend, mert az számolja a prímszámokat.

## 7. HPA

A k8s/python-hpa.yaml a python-backend Deploymentet skálázza 2 és 5 pod között, 50%-os CPU-célnál.

Az 50% a CPU requesthez viszonyít: egy pod 100m-et kér, tehát akkor indul új pod, ha a podok átlagosan 50m-nél többet használnak. Terhelés csökkenésekor a HPA kb. 5 percet vár, mielőtt visszaskáláz.

## 8. Hibatűrés

Egy Python és az Nginx pod törlése után a Kubernetes mindkét esetben automatikusan új podot indított, az alkalmazás elérhető maradt. A részletes válaszok a README.txt-ben vannak.

## 9. Helm

```bash
helm lint ./helm/webapp
helm template webapp ./helm/webapp --namespace ibxds0
./deploy.sh
helm list -n ibxds0
helm status webapp -n ibxds0
helm get values webapp -n ibxds0
```

Módosítás: a helm/webapp/values.yaml átírása után újra ./deploy.sh.

Eltávolítás:

```bash
helm uninstall webapp -n ibxds0
```

Ez törli a release összes erőforrását (Deploymentek, Service-ek, HPA, ConfigMapok). A névtér megmarad, mert azt nem a chart hozta létre, hanem a --create-namespace opció.

## 10. Tesztek

1. Frontend elérése
2. /api/message
3. /api/info többször
4. /api/compute
5. Legalább 2 Python pod
6. kubectl top
7. Terhelés növelése
8. HPA felskálázás
9. HPA visszaskálázás
10. Python pod törlése
11. Nginx pod törlése
12. ConfigMap módosítása
13. Python image frissítése
14. Helm telepítés
15. Helm upgrade
16. Helm uninstall
