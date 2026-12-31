using Godot;

public partial class SlotLukisan : Area3D
{
	[Export] public string IdBenar = "";
	public Marker3D Titik => GetNode<Marker3D>("Titik");

	public Lukisan Isi
	{
		get
		{
			foreach (Node n in Titik.GetChildren())
				if (n is Lukisan l) return l;
			return null;
		}
	}

	public override void _Ready() => AddToGroup("slot");
}
