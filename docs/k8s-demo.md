# Демонстрация Kubernetes (kind)

Кластер: `kind create cluster --name devops` (Kubernetes v1.33.1). Развёртывание версии 1.0.0 и rolling update до 1.1.0 по командам из [README](../README.md#kubernetes-расширение).

```
$ kubectl apply -f k8s/
namespace/task-tracker created
configmap/task-tracker-config created
deployment.apps/task-tracker created
service/task-tracker created

$ curl -s localhost:8080/health   # до обновления
{"status":"ok","uptime_seconds":8.45,"version":"1.0.0"}

$ kubectl -n task-tracker set image deploy/task-tracker task-tracker=task-tracker:1.1.0
$ kubectl -n task-tracker set env deploy/task-tracker APP_VERSION=1.1.0
$ kubectl -n task-tracker rollout status deploy/task-tracker
deployment "task-tracker" successfully rolled out

$ kubectl -n task-tracker get deploy,pods,svc
NAME                           READY   UP-TO-DATE   AVAILABLE   AGE   CONTAINERS     IMAGES               SELECTOR
deployment.apps/task-tracker   2/2     2            2           36s   task-tracker   task-tracker:1.1.0   app=task-tracker

NAME                                READY   STATUS    RESTARTS   AGE   IP           NODE                   NOMINATED NODE   READINESS GATES
pod/task-tracker-74c5487784-8s2l2   1/1     Running   0          10s   10.244.0.8   devops-control-plane   <none>           <none>
pod/task-tracker-74c5487784-hn6tf   1/1     Running   0          16s   10.244.0.7   devops-control-plane   <none>           <none>

NAME                   TYPE       CLUSTER-IP      EXTERNAL-IP   PORT(S)        AGE   SELECTOR
service/task-tracker   NodePort   10.96.231.152   <none>        80:30080/TCP   40s   app=task-tracker

$ kubectl -n task-tracker rollout history deploy/task-tracker
deployment.apps/task-tracker 
REVISION  CHANGE-CAUSE
1         <none>
2         <none>
3         <none>

$ curl -s localhost:8080/health   # после обновления
{"status":"ok","uptime_seconds":18.03,"version":"1.1.0"}

```

RollingUpdate с `maxUnavailable: 0` заменяет поды по одному, сервис остаётся доступен во время обновления. Откат: `kubectl -n task-tracker rollout undo deploy/task-tracker`.
