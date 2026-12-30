using Godot;

public partial class Pedestal : StaticBody3D
{
    [Export] public string IdBenar = "vas";
    [Export] public string TeksPetunjuk = "Tekan E untuk menaruh";

    public Artefak Isi;
    public bool Benar => Isi != null && Isi.Id == IdBenar;

    public override void _Ready()
    {
        AddToGroup("interactable");
        AddToGroup("pedestal");
        Artefak.Dibawa = null;
    }

    public void Interact(Node pemain)
    {
        if (Isi != null || Artefak.Dibawa == null) return;

        Isi = Artefak.Dibawa;
        Artefak.Dibawa = null;
        Isi.Tempat = this;
        Isi.GlobalPosition = GetNode<Marker3D>("TempatArtefak").GlobalPosition;
        Isi.Visible = true;
        Isi.CollisionLayer = 2;

        if (!Benar)
        {
            TeksPetunjuk = "Salah, ambil lagi artefaknya";
            return;
        }

        TeksPetunjuk = "Benar!";
        Isi.CollisionLayer = 0;

        foreach (Node n in GetTree().GetNodesInGroup("pedestal"))
            if (n is Pedestal p && !p.Benar) return;

        GetTree().CurrentScene.GetNodeOrNull("Level1/PintuKeAula")?.QueueFree();
        GD.Print("Level 1 selesai");
    }
}