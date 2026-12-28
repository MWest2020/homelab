---
title: SeaweedFS
sidebar_position: 8
---

# SeaweedFS

Object storage for wordsworth (S3, bucket `wordsworth`), Argo CD app
`seaweedfs` (sync-wave 2), manifests in `cluster-config/infra/seaweedfs/`.

## Shape (since 2026-11-08, wordsworth#193)

| Piece | Manifest | Where |
|---|---|---|
| 3 masters in Raft | `master-statefulset.yaml` | one per worker (required anti-affinity) |
| 2 filers with the S3 gateway, stateless | `filer-deployment.yaml` | any worker, preferably two different ones |
| volume server `seaweedfs-volume-data` | `volume-data-deployment.yaml` | node-01, on the former all-in-one pod's volume |
| 2 volume servers `seaweedfs-volume` | `volume-statefulset.yaml` | the other two workers |

- **Metadata** (which S3 key is which file) is in Postgres: database `seaweedfs`
  on `homelab-pg` (`filer-config.yaml`). So S3 depends on CNPG.
- **Document bytes** are replicated **`001`**: every volume has a copy on a
  second volume server. The masters set this as the default for new volumes.
- **Slots**: 20 per volume server (`-max=20`), two volumes per growth. A server
  stops writing before the node's OS disk fills (`-minFreeSpace=10`).
- Secrets, out of band: `seaweedfs-s3-config` (S3 identities) and `seaweedfs-db`
  (the Postgres password, also in namespace `cnpg-database`).

How it got here, with the rehearsals and the drill:
[SeaweedFS HA migration](seaweedfs-ha-migration.md).

```bash
kubectl -n seaweedfs get pods -o wide   # 3 masters, 3 volume servers, 2 filers
```

## After losing a node: restart the filers

One node can go away without losing data or the master. The filers do keep
trying the lost volume server first, so reads can time out and writes can fail
(in the drill on 8 November, writes failed until the filers were restarted):

```bash
kubectl -n seaweedfs rollout restart deploy/seaweedfs-filer
kubectl -n seaweedfs rollout status deploy/seaweedfs-filer
```

## Set and repair replication (weed shell, imperative)

Replication of existing volumes is master and filer state, not a manifest. Open
a shell with
`kubectl -n seaweedfs exec -it seaweedfs-master-0 -- weed shell -master=seaweedfs-master:9333`:

```
lock
fs.configure -locationPrefix=/buckets/wordsworth/ -replication=001 -apply
volume.configure.replication -collectionPattern=wordsworth -replication=001
volume.fix.replication -collectionPattern=wordsworth -apply
volume.list
unlock
```

- `fs.configure` makes new writes under the bucket land with `001`;
  `volume.configure.replication` changes the existing volumes and
  `volume.fix.replication` makes the missing copies. Copying only adds; the
  originals are not touched.
- Check afterwards with `volume.list` that each wordsworth volume shows on two
  data nodes, and that the bucket's object count and bytes are what they were.
- Copying needs memory: with a 1 GiB limit the pod was OOM-killed on 2026-10-28
  (no data lost), so the volume servers have 2 GiB.

## Object Lock

SeaweedFS 4.39 enforces Object Lock (COMPLIANCE, GOVERNANCE, legal hold) in
its S3 gateway. Proof on this cluster: wordsworth#193 (2026-10-28). A test
object with COMPLIANCE retention cannot be deleted until its retain-until
date; use a short date (minutes) for a test so it can be cleaned up.

## Disk

Every worker's local-path volume sits on the node's OS disk (about 50 GB).
Kubelet node filesystem, used:

| Date | node-01 | node-02 | node-03 |
|---|---|---|---|
| 2026-10-28 | 82 % | 71 % | 78 % |
| 2026-11-28 | 76 % | 68 % | 65 % |
| 2026-12-08 | 77 % | 77 % | 81 % |
| 2026-12-10 | 77 % | 78 % | 81 % |
| 2026-12-23 | 83 % | 79 % | 79 % |
| 2026-12-26 | 63 % | 73 % | 83 % |
| 2026-12-27 | 67 % | 77 % | 54 % |

The control-plane nodes sit at 14-15 % (2026-12-10). Freeing headroom on the
workers is an open roadmap item (`docs/reference/roadmap.yml`). When a disk
fills, new buckets and collections can no longer grow (that blocked the Object
Lock test on 2026-10-04). A slot itself costs no disk until data lands in it.
