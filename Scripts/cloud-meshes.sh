#!/usr/bin/env bash
# Génère des objets 3D sur un GPU loué, depuis WSL ou Linux. Reprenable : un modèle déjà rapatrié n'est pas refait. Une image absente est générée aussi.
#   Scripts/cloud-meshes.sh [-p colab|runpod] [-g GPU] [-t heures] [-n machines] [-s Saved/Assets] [-o Saved/Cloud] Nom...
# colab : uv tool install google-colab-cli --with keyrings.alt, puis « colab usage » pour se connecter.
# runpod : clé d'API (pods en lecture et écriture) dans ~/.runpod-key ; -t borne la durée du pod, côté RunPod.
# -g accepte plusieurs cartes séparées par des virgules chez RunPod, essayées dans l'ordre.
# -n répartit les modèles sur plusieurs machines, dont les journaux vont dans le dossier de sortie.
set -euo pipefail
cd "$(dirname "$0")/.."
provider=colab gpu= hours=3 machines=1 sources=Saved/Assets output=Saved/Cloud tag=v0.50.0
while getopts p:g:t:n:s:o: option; do
	case $option in p) provider=$OPTARG ;; g) gpu=$OPTARG ;; t) hours=$OPTARG ;; n) machines=$OPTARG ;; s) sources=$OPTARG ;; o) output=$OPTARG ;; *) exit 2 ;; esac
done
shift $((OPTIND - 1))
todo=()
for name; do [[ -e $output/props/$name/scene.glb ]] || todo+=("$name"); done
((${#todo[@]})) || exit 0
# File partagée : une machine réserve un modèle en créant son dossier. Une carte introuvable ne bloque donc aucun modèle.
export CLAIMS=${CLAIMS:-$(mktemp -d)}
if ((machines > 1)); then
	mkdir -p "$output"
	for ((i = 0; i < machines; i++)); do
		"$0" -p "$provider" -g "$gpu" -t "$hours" -s "$sources" -o "$output" "${todo[@]}" &> "$output/machine$i.log" &
	done
	wait
	rm -rf "$CLAIMS"
	for name in "${todo[@]}"; do [[ -e $output/props/$name/scene.glb ]] || echo "MANQUANT $name"; done | tee "$output/missing.txt"
	[[ ! -s $output/missing.txt ]]
	exit
fi
steps=meshes
for name in "${todo[@]}"; do [[ -e $sources/images/$name.png ]] || steps='meshes images'; done
waiting() { (($(ls "$CLAIMS" | wc -l) < ${#todo[@]})); }
session=meshes-$(date +%s)-$$
work=$(mktemp -d)

# Chaque fournisseur définit : rent, remote COMMANDE (dans /content), push LOCAL DISTANT, pull DISTANT LOCAL, release.
colab_provider() {
	rent() { colab usage && colab new -s "$session" --gpu "${gpu:-L4}"; }
	remote() {
		printf 'import subprocess, sys\nr = subprocess.run("""%s""", shell=True, cwd="/content", text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)\nprint(r.stdout)\nsys.exit(r.returncode)\n' "$1" \
			| colab exec -s "$session" --timeout 1800
	}
	push() { colab upload -s "$session" "$1" "$2"; }
	pull() { colab download -s "$session" "$1" "$2"; }
	release() { colab stop -s "$session"; colab usage; }
}
runpod_provider() {
	# La clé passe par un descripteur, jamais par la ligne de commande.
	api() { curl -sS --fail-with-body -H @<(printf 'Authorization: Bearer %s' "$(tr -d '\r\n' < ~/.runpod-key)") -H 'Content-Type: application/json' -X "$1" "https://api.runpod.io/v2/pods$2" "${@:3}"; }
	pods() { api GET '' | jq -r --arg name "$session" '.. | objects | select(.name? == $name) | .id'; }
	rent() {
		ssh-keygen -q -t ed25519 -N '' -f "$work/key"
		local pod= card
		for _ in {1..90}; do
			waiting || exit 0
			# Une panne de capacité passe à la carte suivante, puis attend.
			while read -r card; do
				pod=$(jq -n --arg name "$session" --arg gpu "$card" --arg key "$(cat "$work/key.pub")" --arg stop "$(date -u -d "+$hours hours" +%FT%TZ)" '{
					name: $name, image: "runpod/pytorch:3.1.1-cu1290-torch2130-ubuntu2404", gpu: {id: $gpu, count: 1, minCudaVersion: "12.9"}, disk: 40,
					ports: ["22/tcp"], env: {PUBLIC_KEY: $key, SSH_PUBLIC_KEY: $key}, stopAt: $stop, restarts: {policy: "NEVER", terminateOnExit: true}}' \
					| api POST '' -d @- 2> /dev/null) && break 2
				[[ $pod =~ 'no longer any instances'|'not have the resources' ]] || { echo "$pod" >&2; return 1; }
				pod=
			done < <(tr , '\n' <<< "${gpu:-NVIDIA GeForce RTX 4090}")
			sleep 20
		done
		[[ $pod ]] || { echo "Aucune carte disponible" >&2; return 1; }
		jq -r '"\(.gpu.id), \(.cost) $/h, arrêt au plus tard \(.stopAt)"' <<< "$pod"
		for _ in {1..90}; do
			read -r host port < <(api GET "/$(jq -r .id <<< "$pod")" | jq -r '.ssh.direct // empty | "\(.host) \(.port)"') && connect true 2> /dev/null && break
			sleep 10
		done
		connect mkdir -p /content
	}
	options=(-i "$work/key" -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile="$work/hosts" -o ConnectTimeout=10 -o ServerAliveInterval=30 -o BatchMode=yes)
	connect() { ssh "${options[@]}" -p "$port" "root@$host" "$@" < /dev/null; }
	remote() { connect "cd /content && { $1; }" 2>&1; }
	push() { scp -q "${options[@]}" -P "$port" "$1" "root@$host:$2"; }
	pull() { scp -q "${options[@]}" -P "$port" "root@$host:$1" "$2"; }
	# Par le nom et non par l'identifiant : retrouve aussi un pod dont la réponse de création s'est perdue.
	release() {
		for _ in {1..10}; do
			for id in $(pods); do api DELETE "/$id"; done
			sleep 5
			[[ -z $(pods) ]] && { echo "Pod supprimé après $SECONDS s"; return; }
		done
		echo "POD $session PEUT-ÊTRE ACTIF : à supprimer dans la console RunPod" >&2
	}
}
"${provider}_provider"

# La machine est facturée tant qu'elle existe : libérée quoi qu'il arrive.
trap 'set +e; release; rm -rf "$work"' EXIT
trap 'exit 130' INT TERM HUP
tar -czf "$work/job.tgz" Tools/assets/*.py Tools/assets/*.json

rent
push "$work/job.tgz" /content/job.tgz
remote "nvidia-smi -L; tar -xzf job.tgz && mkdir -p Saved/Assets/images && python3 Tools/assets/cloud_server.py $tag $steps"
prepare_image() {
	if [[ -e $sources/$image ]]; then push "$sources/$image" "/content/Saved/Assets/$image"
	else remote "python3 Tools/assets/fetch.py images $name" && pull "/content/Saved/Assets/$image" "$sources/$image"; fi
}
failed=0
for name in "${todo[@]}"; do
	mkdir "$CLAIMS/$name" 2> /dev/null || continue
	image=images/$name.png
	if prepare_image && remote "python3 Tools/assets/fetch.py meshes $name" && mkdir -p "$output/props/$name" && pull "/content/Saved/Assets/props/$name/scene.glb" "$work/scene.glb"; then
		mv "$work/scene.glb" "$output/props/$name/scene.glb"
	elif ((++failed == 2)); then
		# Machine défectueuse : qu'elle ne vide pas la file en échouant sur tout.
		break
	fi
done
((!failed))
