using Godot;

public partial class Interaksi : Area3D
{
	private Lukisan _dibawa;

	public override void _UnhandledInput(InputEvent e)
	{
		if (!e.IsActionPressed("interact"))
		{
			return;
		}

		SlotLukisan dekat = null;
		float jarak = float.MaxValue;

		foreach (Area3D a in GetOverlappingAreas())
		{
			if (a is not SlotLukisan s)
			{
				continue;
			}

			float d = GlobalPosition.DistanceTo(s.GlobalPosition);

			if (d < jarak)
			{
				jarak = d;
				dekat = s;
			}
		}

		if (dekat == null)
		{
			GD.Print("E ditekan, tidak ada slot di dekat pemain");
			return;
		}

		if (_dibawa == null && dekat.Isi != null && dekat.Isi.BisaDiambil)
		{
			_dibawa = dekat.Isi;
			Pindah(_dibawa, GetNode<Marker3D>("TitikBawa"));
			GD.Print("Ambil: " + _dibawa.Id);
		}
		else if (_dibawa != null && dekat.Isi == null)
		{
			GD.Print("Taruh: " + _dibawa.Id);
			Pindah(_dibawa, dekat.Titik);
			_dibawa = null;
			CekMenang();
		}
	}

	private void Pindah(Lukisan l, Node3D tujuan)
	{
		l.Reparent(tujuan, false);
		l.Position = Vector3.Zero;
		l.Rotation = Vector3.Zero;
	}

	private void CekMenang()
	{
		foreach (Node n in GetTree().GetNodesInGroup("slot"))
		{
			if (n is SlotLukisan s && s.IdBenar != "" && s.Isi?.Id != s.IdBenar)
			{
				return;
			}
		}

		GD.Print("LEVEL 1 SELESAI!");
	}
}
