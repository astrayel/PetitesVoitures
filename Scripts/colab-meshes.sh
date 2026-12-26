#!/usr/bin/env bash
# Génère des objets 3D sur un GPU Colab, depuis WSL ou Linux. Reprenable : un modèle déjà rapatrié n'est pas refait.
#   Scripts/colab-meshes.sh [-g L4] [-s Saved/Assets] [-o Saved/Colab] Nom...
# Prérequis : uv tool install google-colab-cli --with keyrings.alt, puis « colab usage » pour se connecter.
set -euo pipefail
cd "$(dirname "$0")/.."
gpu=L4 sources=Saved/Assets output=Saved/Colab tag=v0.50.0 session=meshes
while getopts g:s:o: option; do
	case $option in g) gpu=$OPTARG ;; s) sources=$OPTARG ;; o) output=$OPTARG ;; *) exit 2 ;; esac
done
shift $((OPTIND - 1))
todo=()
for name; do [[ -e $output/props/$name/scene.glb ]] || todo+=("$name"); done
((${#todo[@]})) || exit 0

# Lance une commande sur la machine, depuis le dossier du projet, et rend son code de sortie.
remote() {
	printf 'import subprocess, sys\nr = subprocess.run("""%s""", shell=True, cwd="/content", text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)\nprint(r.stdout)\nsys.exit(r.returncode)\n' "$1" \
		| colab exec -s $session --timeout 1800
}
work=$(mktemp -d)
# La machine est facturée tant qu'elle existe : libérée quoi qu'il arrive.
trap 'colab stop -s $session || true; rm -rf "$work"' EXIT
tar -czf "$work/job.tgz" --transform 's,^images/,Saved/Assets/images/,' Tools/assets/*.py Tools/assets/*.json \
	-C "$(realpath "$sources")" $(printf 'images/%s.png ' "${todo[@]}")

colab usage
colab new -s $session --gpu "$gpu"
colab upload -s $session "$work/job.tgz" /content/job.tgz
remote "nvidia-smi -L; tar -xzf job.tgz && python3 Tools/assets/colab_server.py $tag"
failed=0
for name in "${todo[@]}"; do
	if remote "python3 Tools/assets/fetch.py meshes $name" && mkdir -p "$output/props/$name" \
		&& colab download -s $session "/content/Saved/Assets/props/$name/scene.glb" "$work/scene.glb"; then
		mv "$work/scene.glb" "$output/props/$name/scene.glb"
	else
		failed=1
	fi
done
colab usage
exit $failed
