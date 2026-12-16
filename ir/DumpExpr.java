import org.omg.sysml.interactive.SysMLInteractive;
import org.omg.sysml.interactive.SysMLInteractiveResult;
import org.omg.sysml.lang.sysml.*;

import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

/**
 * 原型 v4：AST → 表达式树（IR）。
 *
 * SysML v2 的表达式编码：调用的实参挂在 ParameterMembership → Feature → FeatureValue → value。
 * 这条路径走通，就意味着「判据机械导出」可以只依赖 AST，不碰模型文本。
 *
 * 用法: java DumpExpr <model.sysml> [out.json]
 */
public class DumpExpr {

    static final StringBuilder JSON = new StringBuilder();

    static String qn(Element e) {
        String n = e.getQualifiedName();
        return n != null ? n : (e instanceof Feature ? featureName((Feature) e) : null);
    }

    /** Feature 的短名（参数、属性引用）。 */
    static String featureName(Feature f) {
        String n = f.getName();
        if (n != null) return n;
        String q = f.getQualifiedName();
        if (q != null) return q.substring(q.lastIndexOf("::") + 2);
        return "?";
    }

    /** 取一个 Feature 上的取值表达式（实参）。 */
    static Expression valueOf(Feature f) {
        for (Relationship r : f.getOwnedRelationship())
            for (Element m : r.getOwnedRelatedElement())
                if (m instanceof FeatureValue) {
                    Expression v = ((FeatureValue) m).getValue();
                    if (v != null) return v;
                    for (Element x : m.getOwnedRelationship().isEmpty() ? List.<Element>of()
                            : ((Relationship) m.getOwnedRelationship().get(0)).getOwnedRelatedElement())
                        if (x instanceof Expression) return (Expression) x;
                    for (Element x : ((FeatureValue) m).getOwnedRelatedElement())
                        if (x instanceof Expression) return (Expression) x;
                }
        return null;
    }

    /** 取 InvocationExpression 的实参表达式列表。 */
    static List<Expression> argsOf(InvocationExpression inv) {
        List<Expression> out = new ArrayList<>();
        for (Relationship r : inv.getOwnedRelationship())
            for (Element m : r.getOwnedRelatedElement())
                if (m instanceof Feature) {
                    Expression v = valueOf((Feature) m);
                    if (v != null) out.add(v);
                }
        return out;
    }

    /** ConstraintUsage 的本体表达式。 */
    static Expression bodyOf(ConstraintUsage cu) {
        for (Relationship r : cu.getOwnedRelationship())
            for (Element m : r.getOwnedRelatedElement())
                if (m instanceof Expression) return (Expression) m;
        // 若指向 constraint def，则取 def 的结果表达式
        Predicate p = cu.getConstraintDefinition();
        if (p instanceof ConstraintDefinition) {
            for (Relationship r : p.getOwnedRelationship())
                for (Element m : r.getOwnedRelatedElement())
                    if (m instanceof Expression) return (Expression) m;
        }
        return null;
    }

    /** 表达式 → 文本（可读形式，直接对应 Python 表达式）。 */
    static String render(Expression e) {
        if (e == null) return "?";
        if (e instanceof OperatorExpression) {
            OperatorExpression op = (OperatorExpression) e;
            List<Expression> as = argsOf(op);
            if (as.isEmpty()) return "<" + op.getOperator() + "(no-args)>";
            if (as.size() == 1) return op.getOperator() + "(" + render(as.get(0)) + ")";
            String o = op.getOperator();
            String joiner = " " + o + " ";
            StringBuilder sb = new StringBuilder();
            for (int i = 0; i < as.size(); i++) {
                if (i > 0) sb.append(joiner);
                sb.append(render(as.get(i)));
            }
            return sb.toString();
        }
        if (e instanceof FeatureReferenceExpression) {
            Feature f = ((FeatureReferenceExpression) e).getReferent();
            return f == null ? "?" : featureName(f);
        }
        if (e instanceof FeatureChainExpression) {
            FeatureChainExpression fc = (FeatureChainExpression) e;
            Feature src = fc.sourceTargetFeature();
            return (src == null ? "?" : featureName(src)) + "." + featureName(fc.getTargetFeature());
        }
        if (e instanceof InvocationExpression) {
            InvocationExpression inv = (InvocationExpression) e;
            Function fn = inv.getFunction();
            String fname = fn == null ? "?" : (fn.getQualifiedName() != null
                    ? fn.getQualifiedName().substring(Math.max(0, fn.getQualifiedName().lastIndexOf("::") + 2))
                    : featureName((Feature) fn));
            StringBuilder sb = new StringBuilder(fname).append("(");
            List<Expression> as = argsOf(inv);
            for (int i = 0; i < as.size(); i++) {
                if (i > 0) sb.append(", ");
                sb.append(render(as.get(i)));
            }
            return sb.append(")").toString();
        }
        if (e instanceof LiteralExpression) {
            String s = e.toString().replaceAll("\\s+", " ").trim();
            return s.length() > 40 ? s.substring(0, 40) : s;
        }
        return e.getClass().getSimpleName();
    }

    static void collect(Element e, List<RequirementDefinition> out) {
        if (e instanceof RequirementDefinition) out.add((RequirementDefinition) e);
        for (Element c : e.getOwnedElement()) collect(c, out);
    }

    public static void main(String[] a) throws Exception {
        SysMLInteractive inst = SysMLInteractive.getInstance();
        inst.loadLibrary(System.getenv("SYSML_LIBRARIES"));
        String content = new String(Files.readAllBytes(Paths.get(a[0])), StandardCharsets.UTF_8);
        if (content.startsWith("\uFEFF")) content = content.substring(1);

        SysMLInteractiveResult res = inst.process(content, true);
        System.out.println("[VALIDATE] syntax=" + res.getSyntaxErrors().size()
                + " semantic=" + res.getSemanticErrors().size()
                + " warnings=" + res.getWarnings().size());

        List<RequirementDefinition> reqs = new ArrayList<>();
        collect(inst.getRootElement(), reqs);
        System.out.println("[REQS] " + reqs.size());

        for (RequirementDefinition r : reqs) {
            System.out.println("\n=============== " + r.getQualifiedName() + " ===============");
            int k = 0;
            for (Element c : r.getOwnedElement()) {
                if (!(c instanceof ConstraintUsage)) continue;
                ConstraintUsage cu = (ConstraintUsage) c;
                k++;
                Expression body = bodyOf(cu);
                System.out.println("  #" + k + "  " + render(body));
                // 参数
                for (Relationship rel : r.getOwnedRelationship())
                    for (Element m : rel.getOwnedRelatedElement())
                        if (m instanceof Feature) {
                            Feature f = (Feature) m;
                            Type t = f.getType().isEmpty() ? null : f.getType().get(0);
                            String tn = t == null ? "?" : (t.getQualifiedName() == null ? t.getName()
                                    : t.getQualifiedName().substring(Math.max(0, t.getQualifiedName().lastIndexOf("::") + 2)));
                            if (!"svc".equals(featureName(f)))
                                System.out.println("       param " + featureName(f) + " : " + tn);
                        }
            }
        }
        System.out.flush();
        System.exit(0);
    }
}
