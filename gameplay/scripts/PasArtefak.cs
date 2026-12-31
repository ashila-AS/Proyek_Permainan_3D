using Godot;

public partial class PasArtefak : Marker3D
{
	[Export]
	public float Ukuran = 0.32f;

	public override void _Ready()
	{
		foreach (Node anak in GetChildren())
		{
			if (anak is Node3D artefak)
			{
				Paskan(artefak);
			}
		}
	}

	private void Paskan(Node3D artefak)
	{
		Aabb kotak = new Aabb();
		bool ada = false;

		foreach (Node n in artefak.FindChildren("*", "MeshInstance3D", true, false))
		{
			MeshInstance3D mesh = (MeshInstance3D)n;
			Transform3D t = mesh.Transform;
			Node induk = mesh.GetParent();

			while (induk != artefak)
			{
				if (induk is Node3D i)
				{
					t = i.Transform * t;
				}

				induk = induk.GetParent();
			}

			Aabb bagian = t * mesh.GetAabb();
			kotak = ada ? kotak.Merge(bagian) : bagian;
			ada = true;
		}

		if (!ada)
		{
			return;
		}

		float skala = Ukuran / kotak.GetLongestAxisSize();
		Vector3 alas = kotak.GetCenter();
		alas.Y = kotak.Position.Y;

		var geser = new Transform3D(
			Basis.FromScale(Vector3.One * skala),
			-alas * skala
		);

		foreach (Node anak in artefak.GetChildren())
		{
			if (anak is Node3D model)
			{
				model.Transform = geser * model.Transform;
			}
		}
	}
}
