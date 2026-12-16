import org.omg.sysml.interactive.SysMLInteractive;
import org.omg.sysml.interactive.SysMLInteractiveResult;
import org.omg.sysml.util.SysMLLibraryUtil;
import org.eclipse.xtext.validation.Issue;
import java.nio.file.*;
import java.util.List;

public class ValidateSysML {
    public static void main(String[] args) throws Exception {
        String libDir = System.getenv("SYSML_LIBRARIES");
        if (libDir != null && !libDir.isEmpty()) {
            // Must be set BEFORE the Guice injector / library provider is built.
            SysMLLibraryUtil.setModelLibraryDirectory(libDir);
            System.out.println("[LIB] " + SysMLLibraryUtil.getModelLibraryPath());
        }
        long t0 = System.currentTimeMillis();
        SysMLInteractive inst = SysMLInteractive.getInstance();
        System.out.println("[INIT] " + (System.currentTimeMillis() - t0) + " ms");

        for (String path : args) {
            String content = new String(Files.readAllBytes(Paths.get(path)), "UTF-8");
            SysMLInteractiveResult res = inst.process(content, false);
            List<Issue> syntax = res.getSyntaxErrors();
            List<Issue> semantic = res.getSemanticErrors();
            List<Issue> warnings = res.getWarnings();

            System.out.println("===== " + Paths.get(path).getFileName() + " =====");
            if (res.getException() != null) {
                System.out.println("[EXCEPTION] " + res.formatException());
            }
            for (Issue i : syntax) {
                System.out.println("[SYNTAX]   line " + i.getLineNumber() + ":" + i.getColumn() + "  " + i.getMessage());
            }
            for (Issue i : semantic) {
                System.out.println("[SEMANTIC] line " + i.getLineNumber() + ":" + i.getColumn() + "  " + i.getMessage());
            }
            for (Issue i : warnings) {
                System.out.println("[WARN]     line " + i.getLineNumber() + ":" + i.getColumn() + "  " + i.getMessage());
            }
            System.out.println("RESULT syntax=" + syntax.size() + " semantic=" + semantic.size()
                + " warnings=" + warnings.size() + " hasErrors=" + res.hasErrors());
        }
        System.out.flush();
        System.exit(0);
    }
}
