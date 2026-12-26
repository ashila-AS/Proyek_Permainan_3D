using Godot;

public partial class ObjekUji : StaticBody3D
{
	[Export] public string TeksPetunjuk = "Tekan E untuk menyalakan";
	private bool _menyala = false;

	public override void _Ready()
	{
		AddToGroup("interactable"); // tanda: objek ini bisa dipakai
	}

	// Dipanggil pemain saat E ditekan
	public void Interact(Node pemain)
	{
		_menyala = !_menyala;
		var kotak = GetNode<MeshInstance3D>("Kotak");
		var bahan = new StandardMaterial3D();

		if (_menyala)
		{
			bahan.AlbedoColor = Colors.Green;
			TeksPetunjuk = "Tekan E untuk mematikan";
		}
		else
		{
			bahan.AlbedoColor = Colors.Red;
			TeksPetunjuk = "Tekan E untuk menyalakan";
		}
		kotak.MaterialOverride = bahan;
	}
}
