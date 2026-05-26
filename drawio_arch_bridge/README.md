# drawio_arch_bridge

Brique Python indépendante pour lire, analyser, modifier et réécrire un fichier `.drawio`.

## Convention V1

- Un bloc normal draw.io = composant système.
- Un lien draw.io entre deux composants = lien système.
- Une note draw.io reliée à un composant = paramètres du composant.
- Une note nommée `Note <nom_du_lien>` = paramètres du lien `<nom_du_lien>`.
- Le contenu utile des notes est écrit en YAML.

## Installation locale

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
pip install -r requirements.txt
```

## Exemple d'utilisation

```python
from drawio_arch_bridge import DrawioArchitectureBridge

bridge = DrawioArchitectureBridge("test.drawio").load()
arch = bridge.extract_architecture()

for c in arch.components:
    print(c.name, c.properties)

for l in arch.links:
    print(l.source_name, "->", l.target_name, l.name, l.properties)

bridge.upsert_link_note("LienL", "type: ethernet\nspeed_mbps: 100\nlatency_us: 50")
bridge.set_link_stroke_color("LienL", "#ff0000")
bridge.save("test_modifie.drawio")
```

## Découplage

Cette brique ne dépend pas du futur moteur de simulation. Elle ne fait que :

1. lire draw.io ;
2. extraire une structure neutre ;
3. modifier le fichier draw.io ;
4. sauvegarder un nouveau `.drawio`.

Le programme principal pourra ensuite importer cette brique.
