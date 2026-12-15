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

Frontend (a három gomb válasza):

![](screenshots/01-frontend-message.png)

![](screenshots/02-frontend-info.png)

![](screenshots/03-frontend-compute.png)

/api/message, /api/info (több különböző hostnév), /api/compute:

![](screenshots/04-api-message.png)

![](screenshots/05-api-info.png)

![](screenshots/06-api-compute.png)

Telepítés után minden erőforrás fut, a kezdeti terhelésnél a HPA már 5 replikára skálázott:

![](screenshots/07-get-all.png)

![](screenshots/08-hpa.png)

![](screenshots/09-top-pods.png)

Alacsony terhelés beállítása, a HPA visszaskáláz 2 replikára:

![](screenshots/10-low-load-config.png)

![](screenshots/11-hpa-scale-down.png)

![](screenshots/12-hpa-events.png)

Közepes terhelés, nő a CPU-használat:

![](screenshots/14-medium-load.png)

Magas terhelés, a replikaszám 5-nél nem lesz több:

![](screenshots/15-high-load.png)

Python és Nginx pod törlése, a Kubernetes újat indít:

![](screenshots/16-pod-delete.png)

ConfigMap módosítása (terhelésgenerátor, Nginx HTML):

![](screenshots/17-configmap-update.png)

Alacsony terhelésnél 2 replika:

![](screenshots/13-hpa-two-replicas.png)

Python image frissítése 2.0-ra, rolling update:

![](screenshots/18-rolling-update.png)

Helm telepítés:

![](screenshots/19-helm-install.png)

Helm upgrade (requestInterval 1 -> 3):

![](screenshots/20-helm-upgrade.png)

Helm uninstall, a névtér megmarad, majd újratelepítés:

![](screenshots/21-helm-uninstall-reinstall.png)

![](screenshots/22-helm-uninstall.png)
